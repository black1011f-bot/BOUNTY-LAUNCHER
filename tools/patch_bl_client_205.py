#!/usr/bin/env python3
"""NWC 1.2.02 second-generation UI: matte graphite + acid-lime, no wallpaper, touch/keyboard layouts."""
from __future__ import annotations

from pathlib import Path
import re
import colorsys

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
SCREENS = JAVA / "ui/screens"
HOME = SCREENS / "BLHomeScene.kt"
DESIGN = SCREENS / "BLDesignSystem.kt"
NAV = SCREENS / "BLLauncherChrome.kt"
MENU = JAVA / "BLClientBMenu.kt"
DASH = SCREENS / "DashboardScreen.kt"
AMBER_THEME = JAVA / "ui/theme/AmberTheme.kt"
AMBER_UI = JAVA / "ui/theme/AmberUi.kt"
AMBER_DIALOGS = JAVA / "ui/components/AmberDialogs.kt"

required = [APP, JAVA, SCREENS, HOME, DESIGN, NAV, MENU, DASH, AMBER_THEME, AMBER_UI, AMBER_DIALOGS]
for path in required:
    if not path.exists():
        raise SystemExit("Required NWC source is missing: " + str(path))

BG = "0xFF0B0E13"
SURFACE = "0xFF171D26"
SURFACE_RAISED = "0xFF202936"
SURFACE_ACTIVE = "0xFF293520"
BORDER = "0xFF344152"
ACCENT = "0xFFD8F36A"
ACCENT_DARK = "0xFF151C0A"
TEXT = "0xFFF4F6F8"
MUTED = "0xFF9DA9B7"
DANGER = "0xFFFF7777"


DESIGN_SOURCE = r'''package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.LocalTextStyle
import androidx.compose.material3.OutlinedButton
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** NWC Neo: matte graphite surfaces, high-contrast typography and one lime action color. */
object NWCColors {
    val Background = Color(0xFF0B0E13)
    val Surface = Color(0xFF171D26)
    val SurfaceRaised = Color(0xFF202936)
    val SurfaceActive = Color(0xFF293520)
    val Border = Color(0xFF344152)
    val BorderStrong = Color(0xFF536273)
    val Accent = Color(0xFFD8F36A)
    val AccentDark = Color(0xFF151C0A)
    val Text = Color(0xFFF4F6F8)
    val Muted = Color(0xFF9DA9B7)
    val Danger = Color(0xFFFF7777)
    val Success = Color(0xFFBDEB82)
}

/** Shared opaque card material. The old blur/glass treatment is intentionally removed. */
fun Modifier.blLiquidGlass(shape: Shape, selected: Boolean = false): Modifier {
    val fill = if (selected) NWCColors.SurfaceActive else NWCColors.Surface
    val edge = if (selected) NWCColors.Accent.copy(alpha = 0.82f) else NWCColors.Border
    return this
        .shadow(if (selected) 8.dp else 2.dp, shape, clip = false)
        .clip(shape)
        .background(fill, shape)
        .border(if (selected) 1.4.dp else 1.dp, edge, shape)
}

fun Modifier.blHomeGlass(shape: Shape, selected: Boolean = false): Modifier =
    this.blLiquidGlass(shape, selected)

@Composable
fun BLBrandFont(content: @Composable () -> Unit) {
    CompositionLocalProvider(
        LocalTextStyle provides LocalTextStyle.current.copy(fontFamily = FontFamily.SansSerif)
    ) {
        content()
    }
}

/** Consistent page title block for every tool and settings screen. */
@Composable
fun BLSectionHeader(
    title: String,
    subtitle: String,
    modifier: Modifier = Modifier,
    actionLabel: String? = null,
    onAction: (() -> Unit)? = null
) {
    Column(
        modifier = modifier.fillMaxWidth()
            .blLiquidGlass(RoundedCornerShape(20.dp), selected = true)
            .padding(horizontal = 17.dp, vertical = 16.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp)
    ) {
        Text(
            "NWC  /  NEW WORLD CRAFT",
            color = NWCColors.Accent,
            fontSize = 8.sp,
            fontWeight = FontWeight.Black,
            letterSpacing = 1.25.sp
        )
        Text(
            title,
            color = NWCColors.Text,
            fontSize = 22.sp,
            lineHeight = 26.sp,
            fontWeight = FontWeight.ExtraBold,
            maxLines = 2
        )
        Text(
            subtitle,
            color = NWCColors.Muted,
            fontSize = 10.sp,
            lineHeight = 15.sp,
            fontWeight = FontWeight.Medium,
            maxLines = 3
        )
        if (actionLabel != null && onAction != null) {
            OutlinedButton(
                onClick = onAction,
                modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp),
                shape = RoundedCornerShape(13.dp),
                border = androidx.compose.foundation.BorderStroke(1.dp, NWCColors.Accent),
                colors = ButtonDefaults.outlinedButtonColors(
                    containerColor = NWCColors.SurfaceRaised,
                    contentColor = NWCColors.Accent
                )
            ) {
                Text(actionLabel, fontSize = 11.sp, fontWeight = FontWeight.Bold, maxLines = 1)
            }
        }
    }
}

@Composable
fun NWCSectionLabel(title: String, subtitle: String? = null, modifier: Modifier = Modifier) {
    Column(modifier = modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(3.dp)) {
        Text(
            title,
            color = NWCColors.Accent,
            fontSize = 9.sp,
            fontWeight = FontWeight.Black,
            letterSpacing = 0.95.sp
        )
        if (!subtitle.isNullOrBlank()) {
            Text(subtitle, color = NWCColors.Muted, fontSize = 9.sp, lineHeight = 13.sp)
        }
    }
}
'''


def ensure_import(source: str, import_line: str) -> str:
    if import_line in source:
        return source
    package_end = source.find("\n")
    if package_end < 0:
        raise SystemExit("Missing Kotlin package declaration for " + import_line)
    return source[:package_end + 1] + "\n" + import_line + "\n" + source[package_end + 1:]


def replace_function(source: str, marker: str, next_marker: str, replacement: str, label: str) -> str:
    start = source.find(marker)
    if start < 0:
        raise SystemExit(label + ": start marker not found")
    end = source.find(next_marker, start + len(marker))
    if end < 0:
        raise SystemExit(label + ": end marker not found")
    return source[:start] + replacement.rstrip() + "\n\n" + source[end:]


# 1) Shared visual system. Every section still using blHomeGlass/blLiquidGlass gets the new NWC look.
DESIGN.write_text(DESIGN_SOURCE, encoding="utf-8")


# 2) Dashboard uses a plain, solid canvas. No user wallpaper, video, generated background or particles.
dash = DASH.read_text(encoding="utf-8")
wallpaper_start = dash.find(
    "            Box(\n"
    "                modifier = Modifier\n"
    "                    .fillMaxSize()\n"
    "                    .drawWithContent {"
)
provider_start = dash.find("            CompositionLocalProvider(", wallpaper_start)
if wallpaper_start < 0 or provider_start < 0:
    raise SystemExit("Could not locate DashboardScreen wallpaper layer.")
dash = dash[:wallpaper_start] + (
    "            Box(Modifier.fillMaxSize().background(Color(0xFF0B0E13)))\n\n"
) + dash[provider_start:]
dash = dash.replace(
    "LocalGlassBackdrop provides (if (liquid) blurBackdrop else null)",
    "LocalGlassBackdrop provides null"
)
dash = dash.replace(
    "LocalChristmasDecor provides christmasDecor",
    "LocalChristmasDecor provides false"
)
# Remove foreground seasonal particles/garlands as well; the UI has no artwork backdrop.
front_start = dash.find("            // Beberapa partikel efek di atas UI")
front_end = dash.find("\n        }\n\n        // Dialog ganti latar belakang", front_start)
if front_start >= 0 and front_end >= 0:
    dash = dash[:front_start] + dash[front_end:]
dash = dash.replace(
    ".background(NuxColors.Ink)",
    ".background(Color(0xFF0B0E13))",
    1
)
# The background picker callback is no longer surfaced as a visible action in the no-wallpaper edition.
dash = dash.replace("onChangeBackground = { showBgDialog = true }", "onChangeBackground = {}")
DASH.write_text(dash, encoding="utf-8")


# 3) Main Home gets the new solid surface, lime launch action, matte shortcuts and keyboard hints.
home = HOME.read_text(encoding="utf-8")
home = re.sub(
    r"Brush\.verticalGradient\(\s*0f to Color\(0x16000000\),\s*0\.48f to Color\(0x08000000\),\s*1f to Color\(0x42000000\)\s*\)",
    "Color(0xFF0B0E13)",
    home,
    count=1
)
home = home.replace(
    "val tint = if (positive) Color(0xFFD4F0D8) else Color.White.copy(alpha = 0.82f)",
    "val tint = if (positive) Color(0xFFBDEB82) else Color(0xFFE0E5EC)"
)
home = home.replace(
    "color = if (primary) Color.White else Color.Transparent,",
    "color = if (primary) Color(0xFFD8F36A) else Color(0xFF171D26),"
)
home = home.replace(
    "Color.White.copy(alpha = if (primary) 0.82f else 0.27f)",
    "if (primary) Color(0xFFE7F8A8) else Color(0xFF344152)"
)
home = home.replace("Color(0xFF171717)", "Color(0xFF151C0A)")
home = home.replace("Color(0xFF505050)", "Color(0xFF45502D)")
home = home.replace(
    '"Открывай нужный инструмент в один тап."',
    '"Коснись карточки или используй пункты меню. Большие зоны удобны на телефоне."'
)
home = home.replace(
    '"8 РАЗДЕЛОВ"',
    '"1–8  •  КЛАВИШИ"'
)
home = home.replace(
    ".clickable(interactionSource = interaction, indication = null, enabled = enabled, onClick = onClick)\n            .blLiquidGlass(shape, selected = primary)",
    ".clickable(interactionSource = interaction, indication = null, enabled = enabled, onClick = onClick)\n            .focusable()\n            .blLiquidGlass(shape, selected = primary)"
)
home = home.replace(
    ".clickable(interactionSource = interaction, indication = null, onClick = onClick)\n            .blLiquidGlass(shape)",
    ".clickable(interactionSource = interaction, indication = null, onClick = onClick)\n            .focusable()\n            .blLiquidGlass(shape)"
)
home = ensure_import(home, "import androidx.compose.foundation.focusable")
HOME.write_text(home, encoding="utf-8")


# 4) The app navigation popup is rebuilt as an indexed, keyboard-addressable navigation panel.
nav = NAV.read_text(encoding="utf-8")
nav = ensure_import(nav, "import androidx.compose.foundation.focusable")
nav = ensure_import(nav, "import androidx.compose.ui.input.key.Key")
nav = ensure_import(nav, "import androidx.compose.ui.input.key.KeyEventType")
nav = ensure_import(nav, "import androidx.compose.ui.input.key.onPreviewKeyEvent")

nav_function = r'''@Composable
fun BLNavigationMenu(
    currentTab: String,
    modifier: Modifier = Modifier,
    onNavigate: (String) -> Unit,
    onOpenAbout: (() -> Unit)? = null
) {
    var expanded by rememberSaveable { mutableStateOf(false) }
    val menuInteraction = remember { MutableInteractionSource() }
    val menuPressed by menuInteraction.collectIsPressedAsState()
    val menuHovered by menuInteraction.collectIsHoveredAsState()
    val menuScale by animateFloatAsState(
        targetValue = if (menuPressed) 0.94f else if (menuHovered) 1.025f else 1f,
        animationSpec = tween(120),
        label = "nwc-nav-scale"
    )
    val selectedRoute = when (currentTab) {
        "create_instance" -> "versions"
        "instance_content", "mods" -> "mods"
        "graphics" -> "fps"
        else -> currentTab
    }

    BoxWithConstraints(
        modifier = modifier
            .onPreviewKeyEvent { event ->
                if (!expanded || event.type != KeyEventType.KeyDown) {
                    false
                } else {
                    val route = when (event.key) {
                        Key.One -> "home"
                        Key.Two -> "versions"
                        Key.Three -> "gui_editor"
                        Key.Four -> "stretch"
                        Key.Five -> "fps"
                        Key.Six -> "features"
                        Key.Seven -> "mods"
                        Key.Eight -> "accounts"
                        Key.Nine -> "crosshair"
                        Key.Zero -> "settings"
                        else -> null
                    }
                    when {
                        event.key == Key.Escape -> { expanded = false; true }
                        route != null -> {
                            expanded = false
                            onNavigate(route)
                            true
                        }
                        else -> false
                    }
                }
            }
            .focusable()
    ) {
        val menuMaxHeight = (maxHeight * 0.86f).coerceAtLeast(220.dp)
        Column(horizontalAlignment = Alignment.End, verticalArrangement = Arrangement.spacedBy(8.dp)) {
            androidx.compose.material3.Surface(
                modifier = Modifier.size(44.dp).scale(menuScale).clip(RoundedCornerShape(14.dp))
                    .hoverable(menuInteraction)
                    .clickable(interactionSource = menuInteraction, indication = null) { expanded = !expanded },
                shape = RoundedCornerShape(14.dp),
                color = Color(0xFF171D26),
                border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFF344152)),
                shadowElevation = 4.dp
            ) {
                Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                    androidx.compose.animation.AnimatedContent(
                        targetState = expanded,
                        transitionSpec = { fadeIn(tween(100)) togetherWith fadeOut(tween(80)) },
                        label = "nwc-nav-icon"
                    ) { open ->
                        Icon(
                            imageVector = if (open) Icons.Outlined.Close else Icons.Outlined.Menu,
                            contentDescription = if (open) "Закрыть навигацию" else "Открыть навигацию",
                            tint = Color(0xFFD8F36A),
                            modifier = Modifier.size(21.dp)
                        )
                    }
                }
            }

            AnimatedVisibility(
                visible = expanded,
                enter = fadeIn(tween(120)) + scaleIn(tween(150), initialScale = 0.97f) +
                    slideInVertically(tween(150)) { -it / 18 },
                exit = fadeOut(tween(90)) + scaleOut(tween(100), targetScale = 0.98f)
            ) {
                androidx.compose.material3.Surface(
                    modifier = Modifier.width(292.dp).heightIn(max = menuMaxHeight),
                    shape = RoundedCornerShape(20.dp),
                    color = Color(0xFF111720),
                    border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFF344152)),
                    shadowElevation = 14.dp
                ) {
                    Column(
                        Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).padding(10.dp),
                        verticalArrangement = Arrangement.spacedBy(5.dp)
                    ) {
                        Row(
                            Modifier.fillMaxWidth().padding(horizontal = 8.dp, vertical = 8.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(10.dp)
                        ) {
                            Image(
                                painter = painterResource(com.israadev.nuxlauncher.R.drawable.bl_client_icon),
                                contentDescription = "New World Craft",
                                contentScale = ContentScale.Crop,
                                modifier = Modifier.size(38.dp).clip(RoundedCornerShape(11.dp))
                            )
                            Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                                Text("New World Craft", color = Color(0xFFF4F6F8),
                                    fontSize = 13.sp, fontWeight = FontWeight.Black)
                                Text("НАВИГАЦИЯ  •  1–0", color = Color(0xFFD8F36A),
                                    fontSize = 8.sp, fontWeight = FontWeight.ExtraBold, letterSpacing = 0.8.sp)
                            }
                        }
                        Box(Modifier.fillMaxWidth().height(1.dp).background(Color(0xFF344152)))
                        val visibleItems = BLQuickNavItems.filter { currentTab != "home" || it.route != "home" }
                        visibleItems.forEachIndexed { index, item ->
                            BLQuickNavRow(
                                item = item,
                                selected = selectedRoute == item.route,
                                delayMillis = index * 12,
                                onClick = {
                                    expanded = false
                                    if (item.route == "about" && onOpenAbout != null) onOpenAbout()
                                    else onNavigate(item.route)
                                }
                            )
                        }
                        Text(
                            "КЛАВИАТУРА: 1–0  •  ESC — ЗАКРЫТЬ",
                            color = Color(0xFF9DA9B7),
                            fontSize = 8.sp,
                            fontWeight = FontWeight.Bold,
                            modifier = Modifier.fillMaxWidth().padding(horizontal = 9.dp, vertical = 6.dp)
                        )
                    }
                }
            }
        }
    }
}'''
nav = replace_function(
    nav,
    "@Composable\nfun BLNavigationMenu(",
    "@Composable\nprivate fun BLQuickNavRow(",
    nav_function,
    "rebuild app navigation"
)
nav = nav.replace(
    'BLQuickNavItem("Растяг", "stretch")',
    'BLQuickNavItem("Растяжение", "stretch")'
)
nav = nav.replace(
    'BLQuickNavItem("О клиенте", "about")',
    'BLQuickNavItem("О New World Craft", "about")'
)
nav = re.sub(r"(?m)^private val BLNavBlack = Color\([^)]+\)$", "private val BLNavBlack = Color(0xFF111720)", nav)
nav = re.sub(r"(?m)^private val BLNavSurface = Color\([^)]+\)$", "private val BLNavSurface = Color(0xFFD8F36A)", nav)
nav = re.sub(r"(?m)^private val BLNavLine = Color\([^)]+\)$", "private val BLNavLine = Color(0xFF344152)", nav)
nav = re.sub(r"(?m)^private val BLNavWhite = Color\([^)]+\)$", "private val BLNavWhite = Color(0xFFF4F6F8)", nav)
nav = re.sub(r"(?m)^private val BLNavMuted = Color\([^)]+\)$", "private val BLNavMuted = Color(0xFF9DA9B7)", nav)
# Make each nav item a proper focus target and show a small keyboard shortcut.
nav = nav.replace(
    ".clickable(interactionSource = rowInteraction, indication = null, onClick = onClick),",
    ".clickable(interactionSource = rowInteraction, indication = null, onClick = onClick)\n                .focusable(),"
)
nav = nav.replace('color = if (selected) Color.White else Color(0xFFE0E4E9)', 'color = if (selected) Color(0xFF151C0A) else Color(0xFFE0E5EC)')
nav = nav.replace('color = if (selected) Color.White else Color(0xFFD0D0D0)', 'color = if (selected) Color(0xFF151C0A) else Color(0xFFE0E5EC)')
nav = nav.replace('color = if (selected) Color.White else Color(0xFFE0E4E9)', 'color = if (selected) Color(0xFF151C0A) else Color(0xFFE0E5EC)')
nav = nav.replace('color = if (selected) Color.White else Color(0xFFD0D0D0)', 'color = if (selected) Color(0xFF151C0A) else Color(0xFFE0E5EC)')
# Ensure active row's label contrasts against the lime selection fill.
nav = nav.replace(
    "color = if (selected) Color.White else BLNavMuted,",
    "color = if (selected) Color(0xFF151C0A) else BLNavMuted,"
)
NAV.write_text(nav, encoding="utf-8")


# 5) Rebuild the in-game menu from its function boundary. Hotkey persistence and page enum stay intact;
# every visual component is new and no wallpaper/video is rendered behind the panel.
menu = MENU.read_text(encoding="utf-8")
menu = ensure_import(menu, "import androidx.compose.foundation.focusable")
menu = ensure_import(menu, "import androidx.compose.foundation.border")
menu = ensure_import(menu, "import androidx.compose.foundation.layout.BoxWithConstraints")
menu = ensure_import(menu, "import androidx.compose.foundation.layout.heightIn")
menu = ensure_import(menu, "import androidx.compose.ui.input.key.Key")
menu = ensure_import(menu, "import androidx.compose.ui.input.key.KeyEventType")
menu = ensure_import(menu, "import androidx.compose.ui.input.key.onPreviewKeyEvent")

menu_start = menu.find("@Composable\nfun BLClientBMenu(")
if menu_start < 0:
    raise SystemExit("Generated BL-Menu composable is missing.")
menu_prefix = menu[:menu_start]
# Use new values even if an old color declaration is referenced by a helper.
menu_prefix = re.sub(r"private val BMenuSurface = Color\([^)]+\)", "private val BMenuSurface = Color(0xFF0B0E13)", menu_prefix)
menu_prefix = re.sub(r"private val BMenuCard = Color\([^)]+\)", "private val BMenuCard = Color(0xFF171D26)", menu_prefix)
menu_prefix = re.sub(r"private val BMenuLine = Color\([^)]+\)", "private val BMenuLine = Color(0xFF344152)", menu_prefix)
menu_prefix = re.sub(r"private val BMenuText = Color\([^)]+\)", "private val BMenuText = Color(0xFFF4F6F8)", menu_prefix)
menu_prefix = re.sub(r"private val BMenuMuted = Color\([^)]+\)", "private val BMenuMuted = Color(0xFF9DA9B7)", menu_prefix)
menu_prefix = re.sub(r"private val BMenuSelected = Color\([^)]+\)", "private val BMenuSelected = Color(0xFF293520)", menu_prefix)

MENU_UI = r'''private val NWCMenuAccent = Color(0xFFD8F36A)
private val NWCMenuInk = Color(0xFF0B0E13)
private val NWCMenuPanel = Color(0xFF171D26)
private val NWCMenuPanelRaised = Color(0xFF202936)
private val NWCMenuBorder = Color(0xFF344152)
private val NWCMenuText = Color(0xFFF4F6F8)
private val NWCMenuMuted = Color(0xFF9DA9B7)
private val NWCMenuDanger = Color(0xFFFF7777)

@Composable
fun BLClientBMenu(
    visible: Boolean,
    instanceName: String,
    mcVersion: String,
    controlsVisible: Boolean,
    stretchMinecraft: Boolean,
    onDismiss: () -> Unit,
    onOpenGameSettings: () -> Unit,
    onRequestKeyboard: () -> Unit,
    onToggleControls: () -> Unit,
    onOpenCustomGui: () -> Unit,
    onOpenConsoleLog: () -> Unit,
    onToggleRecord: () -> Unit,
    onStretchMinecraftChange: (Boolean) -> Unit,
    onExitRequest: () -> Unit
) {
    val context = LocalContext.current
    val keyCode by BLClientBMenuHotkey.keyCode.collectAsState()
    var waitingForKey by remember { mutableStateOf(false) }
    var page by remember { mutableStateOf(BMenuPage.HOME) }

    LaunchedEffect(context) {
        BLClientBMenuHotkey.load(context)
    }
    if (!visible) return

    Dialog(
        onDismissRequest = onDismiss,
        properties = DialogProperties(usePlatformDefaultWidth = false, decorFitsSystemWindows = false)
    ) {
        BoxWithConstraints(
            Modifier.fillMaxSize()
                .background(Color.Black.copy(alpha = 0.68f))
                .onPreviewKeyEvent { event ->
                    if (event.type != KeyEventType.KeyDown) {
                        false
                    } else {
                        val target = when (event.key) {
                            Key.One -> BMenuPage.HOME
                            Key.Two -> BMenuPage.CONTROLS
                            Key.Three -> BMenuPage.DISPLAY
                            Key.Four -> BMenuPage.RECORD
                            Key.Five -> BMenuPage.SESSION
                            else -> null
                        }
                        when {
                            event.key == Key.Escape -> { onDismiss(); true }
                            target != null -> { page = target; true }
                            else -> false
                        }
                    }
                }
                .focusable(),
            contentAlignment = Alignment.Center
        ) {
            val panelHeight = (maxHeight * 0.90f).coerceAtMost(720.dp)
            val railWidth = if (maxWidth < 640.dp) 136.dp else 184.dp
            Row(
                Modifier.fillMaxWidth(0.96f)
                    .widthIn(max = 980.dp)
                    .heightIn(max = panelHeight)
                    .clip(RoundedCornerShape(24.dp))
                    .background(NWCMenuInk)
                    .border(1.dp, NWCMenuBorder, RoundedCornerShape(24.dp))
            ) {
                Column(
                    Modifier.width(railWidth).fillMaxHeight()
                        .background(Color(0xFF111720))
                        .padding(if (maxWidth < 640.dp) 9.dp else 14.dp),
                    verticalArrangement = Arrangement.spacedBy(7.dp)
                ) {
                    Row(
                        Modifier.fillMaxWidth().padding(vertical = 5.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        Image(
                            painter = painterResource(com.israadev.nuxlauncher.R.drawable.bl_client_icon),
                            contentDescription = "New World Craft",
                            contentScale = ContentScale.Crop,
                            modifier = Modifier.size(34.dp).clip(RoundedCornerShape(10.dp))
                        )
                        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(1.dp)) {
                            Text("NEW WORLD", color = NWCMenuText, fontSize = 9.sp,
                                fontWeight = FontWeight.Black, maxLines = 1)
                            Text("CRAFT", color = NWCMenuAccent, fontSize = 9.sp,
                                fontWeight = FontWeight.Black, letterSpacing = 0.8.sp)
                        }
                    }
                    Box(Modifier.fillMaxWidth().height(1.dp).background(NWCMenuBorder))
                    Text(
                        "РАЗДЕЛЫ",
                        color = NWCMenuMuted,
                        fontSize = 8.sp,
                        fontWeight = FontWeight.Black,
                        letterSpacing = 1.sp,
                        modifier = Modifier.padding(start = 4.dp, top = 7.dp, bottom = 2.dp)
                    )
                    BMenuNavItem(BMenuPage.HOME, page == BMenuPage.HOME, "1") { page = BMenuPage.HOME }
                    BMenuNavItem(BMenuPage.CONTROLS, page == BMenuPage.CONTROLS, "2") { page = BMenuPage.CONTROLS }
                    BMenuNavItem(BMenuPage.DISPLAY, page == BMenuPage.DISPLAY, "3") { page = BMenuPage.DISPLAY }
                    BMenuNavItem(BMenuPage.RECORD, page == BMenuPage.RECORD, "4") { page = BMenuPage.RECORD }
                    BMenuNavItem(BMenuPage.SESSION, page == BMenuPage.SESSION, "5") { page = BMenuPage.SESSION }
                    Spacer(Modifier.weight(1f))
                    Column(
                        Modifier.fillMaxWidth().clip(RoundedCornerShape(13.dp))
                            .background(NWCMenuPanel).padding(9.dp),
                        verticalArrangement = Arrangement.spacedBy(3.dp)
                    ) {
                        Text("КЛАВИАТУРА", color = NWCMenuAccent, fontSize = 8.sp, fontWeight = FontWeight.Black)
                        Text("1–5  вкладки", color = NWCMenuMuted, fontSize = 8.sp)
                        Text("ESC  закрыть", color = NWCMenuMuted, fontSize = 8.sp)
                    }
                }

                Column(
                    Modifier.weight(1f).fillMaxHeight().padding(
                        horizontal = if (maxWidth < 640.dp) 12.dp else 20.dp,
                        vertical = 15.dp
                    ),
                    verticalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    Row(
                        Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                            Text(
                                "ИГРОВАЯ ПАНЕЛЬ",
                                color = NWCMenuAccent,
                                fontSize = 8.sp,
                                fontWeight = FontWeight.Black,
                                letterSpacing = 1.1.sp
                            )
                            Text(
                                page.label,
                                color = NWCMenuText,
                                fontSize = if (maxWidth < 640.dp) 18.sp else 22.sp,
                                fontWeight = FontWeight.ExtraBold,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                        }
                        Box(
                            Modifier.clip(RoundedCornerShape(10.dp))
                                .background(NWCMenuPanelRaised)
                                .clickable(onClick = onDismiss)
                                .focusable()
                                .padding(horizontal = 12.dp, vertical = 10.dp)
                        ) {
                            Icon(Icons.Outlined.Close, contentDescription = "Закрыть меню",
                                tint = NWCMenuText, modifier = Modifier.size(17.dp))
                        }
                    }

                    Row(
                        Modifier.fillMaxWidth().clip(RoundedCornerShape(15.dp))
                            .background(NWCMenuPanel).border(1.dp, NWCMenuBorder, RoundedCornerShape(15.dp))
                            .padding(horizontal = 13.dp, vertical = 10.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(9.dp)
                    ) {
                        Icon(Icons.Outlined.Home, contentDescription = null, tint = NWCMenuAccent, modifier = Modifier.size(18.dp))
                        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                            Text(instanceName, color = NWCMenuText, fontSize = 11.sp,
                                fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                            Text("Minecraft Java  $mcVersion", color = NWCMenuMuted, fontSize = 9.sp)
                        }
                        Text(
                            if (controlsVisible) "TOUCH ON" else "TOUCH OFF",
                            color = if (controlsVisible) NWCMenuAccent else NWCMenuMuted,
                            fontSize = 7.sp,
                            fontWeight = FontWeight.Black
                        )
                    }

                    Column(
                        Modifier.weight(1f).fillMaxWidth().verticalScroll(rememberScrollState()),
                        verticalArrangement = Arrangement.spacedBy(9.dp)
                    ) {
                        when (page) {
                            BMenuPage.HOME -> {
                                BMenuSectionTitle("БЫСТРЫЕ ДЕЙСТВИЯ")
                                BMenuAction("Настройки игры", "Параметры текущей сборки", Icons.Outlined.Settings, "OPEN") {
                                    onDismiss(); onOpenGameSettings()
                                }
                                BMenuAction("Консоль и логи", "Журнал этого запуска Minecraft", Icons.Outlined.ListAlt, "LOG") {
                                    onDismiss(); onOpenConsoleLog()
                                }
                                BMenuSectionTitle("ГОРЯЧАЯ КЛАВИША")
                                BMenuAction(
                                    if (waitingForKey) "Нажми новую клавишу…" else "Назначить клавишу меню",
                                    "Сейчас назначена: " + KeyEvent.keyCodeToString(keyCode),
                                    Icons.Outlined.Keyboard,
                                    "KEY"
                                ) {
                                    waitingForKey = true
                                    BLClientBMenuHotkey.beginCapture(context) { waitingForKey = false }
                                }
                                BMenuHint("Назначение сохраняется между игровыми сессиями. Остальные клавиши Minecraft не перехватываются.")
                            }
                            BMenuPage.CONTROLS -> {
                                BMenuSectionTitle("ВВОД И УПРАВЛЕНИЕ")
                                BMenuAction("Открыть клавиатуру", "Показать экранную клавиатуру Android", Icons.Outlined.Keyboard, "KEY") {
                                    onDismiss(); onRequestKeyboard()
                                }
                                BMenuAction(
                                    if (controlsVisible) "Скрыть сенсорные кнопки" else "Показать сенсорные кнопки",
                                    "Включить или убрать экранные игровые кнопки",
                                    Icons.Outlined.Tune,
                                    if (controlsVisible) "ON" else "OFF",
                                    active = controlsVisible
                                ) {
                                    onDismiss(); onToggleControls()
                                }
                                BMenuAction("Редактор раскладки", "Размер, положение и прозрачность кнопок", Icons.Outlined.Settings, "EDIT") {
                                    onDismiss(); onOpenCustomGui()
                                }
                                BMenuHint("С физической клавиатурой используй Tab для перехода между действиями и Enter для выбора.")
                            }
                            BMenuPage.DISPLAY -> {
                                BMenuSectionTitle("ЭКРАН И МАСШТАБ")
                                BMenuAction(
                                    if (stretchMinecraft) "Отключить растяжение" else "Включить растяжение",
                                    if (stretchMinecraft) "Изображение сейчас растянуто." else "Растянуть изображение Minecraft на весь экран.",
                                    Icons.Outlined.Tune,
                                    if (stretchMinecraft) "ON" else "OFF",
                                    active = stretchMinecraft
                                ) { onStretchMinecraftChange(!stretchMinecraft) }
                                BMenuHint("Изменяется игровой буфер. Системные панели Android и меню управления не растягиваются.")
                            }
                            BMenuPage.RECORD -> {
                                BMenuSectionTitle("ЗАПИСЬ И КАДР")
                                BMenuAction("Начать / остановить запись", "Записать экран Minecraft", Icons.Outlined.Videocam, "REC") {
                                    onDismiss(); onToggleRecord()
                                }
                                BMenuHint("Пока панель открыта, запись автоматически приостанавливается и продолжается после закрытия.")
                            }
                            BMenuPage.SESSION -> {
                                BMenuSectionTitle("ЗАВЕРШЕНИЕ СЕАНСА")
                                BMenuAction("Выйти из Minecraft", "Закрыть текущую игровую сессию", Icons.Outlined.Close, "EXIT", danger = true) {
                                    onDismiss(); onExitRequest()
                                }
                                BMenuAction("Вернуться в игру", "Закрыть панель и продолжить", Icons.Outlined.Home, "ESC") {
                                    onDismiss()
                                }
                            }
                        }
                    }

                    Row(
                        Modifier.fillMaxWidth().padding(top = 1.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Text("NEW WORLD CRAFT  •  NWC", color = NWCMenuMuted,
                            fontSize = 7.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.65.sp)
                        Text("1–5 ВКЛАДКИ   •   ESC ЗАКРЫТЬ", color = NWCMenuAccent,
                            fontSize = 7.sp, fontWeight = FontWeight.Black)
                    }
                }
            }
        }
    }
}

@Composable
private fun BMenuNavItem(
    page: BMenuPage,
    selected: Boolean,
    shortcut: String,
    onClick: () -> Unit
) {
    val shape = RoundedCornerShape(13.dp)
    Row(
        Modifier.fillMaxWidth().heightIn(min = 48.dp).clip(shape)
            .background(if (selected) NWCMenuAccent else Color.Transparent)
            .clickable(onClick = onClick).focusable()
            .padding(horizontal = 9.dp, vertical = 9.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        Icon(
            page.icon,
            contentDescription = null,
            tint = if (selected) NWCMenuAccentDark else NWCMenuText.copy(alpha = 0.84f),
            modifier = Modifier.size(18.dp)
        )
        Text(
            page.label,
            color = if (selected) NWCMenuAccentDark else NWCMenuText,
            fontSize = 9.sp,
            fontWeight = if (selected) FontWeight.Black else FontWeight.SemiBold,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            modifier = Modifier.weight(1f)
        )
        Text(
            shortcut,
            color = if (selected) NWCMenuAccentDark.copy(alpha = 0.70f) else NWCMenuMuted,
            fontSize = 8.sp,
            fontWeight = FontWeight.Black
        )
    }
}

@Composable
private fun BMenuSectionTitle(title: String) {
    Text(
        title,
        color = NWCMenuAccent,
        fontSize = 8.sp,
        fontWeight = FontWeight.Black,
        letterSpacing = 1.05.sp,
        modifier = Modifier.padding(start = 3.dp, top = 7.dp, bottom = 1.dp)
    )
}

@Composable
private fun BMenuHint(text: String) {
    Text(
        text,
        color = NWCMenuMuted,
        fontSize = 9.sp,
        lineHeight = 14.sp,
        modifier = Modifier.padding(horizontal = 3.dp, vertical = 3.dp)
    )
}

@Composable
private fun BMenuAction(
    title: String,
    subtitle: String,
    icon: ImageVector,
    keyHint: String,
    active: Boolean = false,
    danger: Boolean = false,
    onClick: () -> Unit
) {
    val shape = RoundedCornerShape(15.dp)
    Row(
        Modifier.fillMaxWidth().heightIn(min = 62.dp).clip(shape)
            .background(if (active) NWCMenuPanelRaised else NWCMenuPanel)
            .border(1.dp, if (active) NWCMenuAccent.copy(alpha = 0.75f) else NWCMenuBorder, shape)
            .clickable(onClick = onClick).focusable()
            .padding(horizontal = 12.dp, vertical = 10.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        Box(
            Modifier.size(38.dp).clip(RoundedCornerShape(12.dp))
                .background(if (active) NWCMenuAccent else Color(0xFF293341)),
            contentAlignment = Alignment.Center
        ) {
            Icon(
                icon,
                contentDescription = null,
                tint = if (active) NWCMenuAccentDark else if (danger) NWCMenuDanger else NWCMenuText,
                modifier = Modifier.size(19.dp)
            )
        }
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
            Text(
                title,
                color = if (danger) NWCMenuDanger else NWCMenuText,
                fontSize = 11.sp,
                fontWeight = FontWeight.Bold,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )
            Text(
                subtitle,
                color = NWCMenuMuted,
                fontSize = 9.sp,
                lineHeight = 13.sp,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis
            )
        }
        Text(
            keyHint,
            color = if (danger) NWCMenuDanger else NWCMenuAccent,
            fontSize = 8.sp,
            fontWeight = FontWeight.Black
        )
    }
}

private val NWCMenuAccentDark = Color(0xFF151C0A)
'''
menu = menu_prefix + MENU_UI
menu = ensure_import(menu, "import androidx.compose.foundation.layout.BoxWithConstraints")
menu = ensure_import(menu, "import androidx.compose.ui.input.key.Key")
menu = ensure_import(menu, "import androidx.compose.ui.input.key.KeyEventType")
menu = ensure_import(menu, "import androidx.compose.ui.input.key.onPreviewKeyEvent")
MENU.write_text(menu, encoding="utf-8")


# 6) Refresh global brand palette, dialogs, feature cards, versions and controls.
theme = AMBER_THEME.read_text(encoding="utf-8")
theme = re.sub(
    r"object Amber \{.*?\n\}",
    r'''object Amber {
    val Ink = Color(0xFF0B0E13)
    val Yellow = Color(0xFFD8F36A)
    val YellowSoft = Color(0xFFE7F8A8)
    val YellowTint = Color(0x26D8F36A)
    val Panel = Color(0xFF171D26)
    val Glass = Color(0xFF202936)
    val Fill = Color(0xFF202936)
    val Line = Color(0xFF344152)
    val LineStrong = Color(0xFF536273)
    val Press = Color(0x26D8F36A)
    val Text = Color(0xFFF4F6F8)
    val TextDim = Color(0xFF9DA9B7)
    val TextFaint = Color(0xFF788594)
    val Danger = Color(0xFFFF7777)
    val DangerSoft = Color(0xFFFFA0A0)
    val DangerTint = Color(0x22FF7777)
    val Good = Color(0xFFBDEB82)
}''',
    theme,
    count=1,
    flags=re.S
)
AMBER_THEME.write_text(theme, encoding="utf-8")

amber_ui = AMBER_UI.read_text(encoding="utf-8")
accent_block = r'''val AMBER_ACCENTS = listOf(
    accentOf("lime", "Lime", Color(0xFFD8F36A)),
    accentOf("mint", "Mint", Color(0xFF8FE0B2)),
    accentOf("amber", "Amber", Color(0xFFFFC46B)),
    accentOf("coral", "Coral", Color(0xFFFF8274)),
    accentOf("violet", "Violet", Color(0xFFB6A1FF)),
    accentOf("silver", "Silver", Color(0xFFD7DEE8))
)'''
amber_ui, count = re.subn(r"val AMBER_ACCENTS = listOf\(.*?\n\)", accent_block, amber_ui, count=1, flags=re.S)
if count != 1:
    raise SystemExit("Could not refresh the app accent palette.")
amber_ui = amber_ui.replace(
    'val AMBER_QUICK_SOLID_IDS = listOf("navy", "green", "purple", "red", "amber")',
    'val AMBER_QUICK_SOLID_IDS = listOf("lime", "mint", "amber", "coral", "silver")'
)
amber_ui = amber_ui.replace(
    'val AMBER_QUICK_GRADIENT_IDS = listOf("dusk", "dawn", "ocean", "aurora")',
    'val AMBER_QUICK_GRADIENT_IDS = listOf("lime", "mint", "amber", "coral")'
)
amber_ui = amber_ui.replace(
    'private var accentPreset by mutableStateOf(AMBER_ACCENTS.first())',
    'private var accentPreset by mutableStateOf(AMBER_ACCENTS.first())'
)
amber_ui = amber_ui.replace(
    'Color(0x85000000)',
    'Color(0xFF171D26)'
)
amber_ui = amber_ui.replace(
    'Color(0x14FFFFFF)',
    'Color(0xFF202936)'
)
amber_ui = amber_ui.replace(
    'Color(0x24FFFFFF)',
    'Color(0xFF344152)'
)
amber_ui = amber_ui.replace(
    'Color(0x40FFFFFF)',
    'Color(0xFF536273)'
)
amber_ui = amber_ui.replace(
    'Color(0xD11B1720)',
    'Color(0xFF171D26)'
)
amber_ui = amber_ui.replace(
    'Color(0x3DFFFFFF)',
    'Color(0xFF344152)'
)
amber_ui = amber_ui.replace(
    'Color(0xF2121217)',
    'Color(0xFF202936)'
)
AMBER_UI.write_text(amber_ui, encoding="utf-8")

dialogs = AMBER_DIALOGS.read_text(encoding="utf-8")
dialogs = dialogs.replace("AmberButtonStyle.Primary -> Amber.Yellow", "AmberButtonStyle.Primary -> Amber.Yellow")
dialogs = dialogs.replace("style == AmberButtonStyle.Ghost -> Amber.Text", "style == AmberButtonStyle.Ghost -> Amber.Text")
# Dialog action targets are focusable and have larger minimum height for touch.
dialogs = ensure_import(dialogs, "import androidx.compose.foundation.focusable")
dialogs = dialogs.replace(
    ".height(height)\n        .clip(shape)",
    ".height(maxOf(height, 48.dp))\n        .focusable()\n        .clip(shape)",
    1
)
AMBER_DIALOGS.write_text(dialogs, encoding="utf-8")

# Shared FPS screen controls get a readable lime track and modern system type.
fps = SCREENS / "BLFpsSettingsScreen.kt"
fps_text = fps.read_text(encoding="utf-8")
fps_text = fps_text.replace(
    "val Border = Color.White\n    val Primary = Color.White\n    val Secondary = Color.White.copy(alpha = 0.74f)\n    val Button = Color.White.copy(alpha = 0.16f)\n    val ButtonText = Color.White",
    "val Border = Color(0xFF536273)\n    val Primary = Color(0xFFD8F36A)\n    val Secondary = Color(0xFF9DA9B7)\n    val Button = Color(0xFF202936)\n    val ButtonText = Color(0xFFF4F6F8)"
)
fps_text = re.sub(
    r"FontFamily\(android\.graphics\.Typeface\.createFromAsset\(context\.assets, \"fonts/Baloo2\.ttf\"\)\)",
    "FontFamily.SansSerif",
    fps_text
)
fps_text = fps_text.replace(
    "checkedThumbColor = Color(0xFF171717),\n                checkedTrackColor = Color.White.copy(alpha = 0.84f),\n                checkedBorderColor = Color.White.copy(alpha = 0.92f),",
    "checkedThumbColor = Color(0xFF151C0A),\n                checkedTrackColor = Color(0xFFD8F36A),\n                checkedBorderColor = Color(0xFFD8F36A),"
)
fps_text = fps_text.replace(
    "activeTrackColor = BLFpsGlass.Primary,",
    "activeTrackColor = BLFpsGlass.Primary,"
)
fps.write_text(fps_text, encoding="utf-8")

features = SCREENS / "BLFeaturesScreen.kt"
features_text = features.read_text(encoding="utf-8")
features_text = re.sub(
    r"private object BLFeatureColors \{.*?\n\}",
    r'''private object BLFeatureColors {
    val Background = Color(0xFF0B0E13)
    val Card = Color(0xFF171D26)
    val Nested = Color(0xFF202936)
    val Border = Color(0xFF344152)
    val Primary = Color(0xFFF4F6F8)
    val Secondary = Color(0xFF9DA9B7)
    val Button = Color(0xFFD8F36A)
    val ButtonText = Color(0xFF151C0A)
}''',
    features_text,
    count=1,
    flags=re.S
)
features_text = re.sub(
    r"val font = remember\(context\) \{\s*runCatching \{ FontFamily\(Typeface\.createFromAsset\(context\.assets, \"fonts/Baloo2\.ttf\"\)\) \}\s*\.getOrElse \{ FontFamily\.Default \}\s*\}",
    "val font = remember(context) { FontFamily.SansSerif }",
    features_text,
    count=1
)
features_text = features_text.replace(
    "checkedThumbColor = Color.White,\n                    checkedTrackColor = Color.White.copy(alpha = 0.42f),\n                    checkedBorderColor = Color.White.copy(alpha = 0.76f),",
    "checkedThumbColor = Color(0xFF151C0A),\n                    checkedTrackColor = Color(0xFFD8F36A),\n                    checkedBorderColor = Color(0xFFD8F36A),"
)
FEATURES_FILE = features
features.write_text(features_text, encoding="utf-8")

# Versions and tools reuse the solid NWC surfaces. Update their status/accent chips.
versions = SCREENS / "BLVersionsScreen.kt"
v = versions.read_text(encoding="utf-8")
for old, new in (
    ("private val BLVBgPanel = Color.White.copy(alpha = 0.10f)", "private val BLVBgPanel = Color(0xFF171D26)"),
    ("private val BLVCard = Color.White.copy(alpha = 0.11f)", "private val BLVCard = Color(0xFF171D26)"),
    ("private val BLVCardActive = Color.White.copy(alpha = 0.18f)", "private val BLVCardActive = Color(0xFF293520)"),
    ("private val BLVBorder = Color.White.copy(alpha = 0.34f)", "private val BLVBorder = Color(0xFF344152)"),
    ("private val BLVMuted = Color.White.copy(alpha = 0.74f)", "private val BLVMuted = Color(0xFF9DA9B7)"),
    ("private val BLVSoft = Color.White.copy(alpha = 0.88f)", "private val BLVSoft = Color(0xFFCBD3DE)"),
    ("private val BLVAccent = Color.White.copy(alpha = 0.20f)", "private val BLVAccent = Color(0xFFD8F36A)"),
    ("private val BLVDark = Color(0xFF263440)", "private val BLVDark = Color(0xFF151C0A)")
):
    v = v.replace(old, new)
v = v.replace('Text("BOUNTY LAUNCHER  /  MINECRAFT JAVA"', 'Text("NEW WORLD CRAFT  /  MINECRAFT JAVA"')
versions.write_text(v, encoding="utf-8")

# Stretch/crosshair/graphics cards adopt the same lime controls and solid panel fills.
stretch = SCREENS / "BLStretchSettingsScreen.kt"
s = stretch.read_text(encoding="utf-8")
s = s.replace("thumbColor = Color.White,", "thumbColor = Color(0xFFD8F36A),")
s = s.replace("activeTrackColor = Color.White,", "activeTrackColor = Color(0xFFD8F36A),")
s = s.replace("checkedThumbColor = Color.White,", "checkedThumbColor = Color(0xFF151C0A),")
s = s.replace("checkedTrackColor = Color.White.copy(alpha = 0.42f),", "checkedTrackColor = Color(0xFFD8F36A),")
s = s.replace("checkedBorderColor = Color.White.copy(alpha = 0.72f),", "checkedBorderColor = Color(0xFFD8F36A),")
s = s.replace('"РАСТЯГ"', '"РАСТЯЖЕНИЕ"')
stretch.write_text(s, encoding="utf-8")

crosshair = SCREENS / "BLCrosshairSettingsScreen.kt"
c = crosshair.read_text(encoding="utf-8")
c = c.replace(".background(Color.Black)", ".background(Color(0xFF0B0E13))")
c = c.replace("background(if (active) Color.White else Color.Black.copy(alpha = 0.35f))",
              "background(if (active) Color(0xFFD8F36A) else Color(0xFF202936))")
c = c.replace("color = if (active) Color.Black else Color.White",
              "color = if (active) Color(0xFF151C0A) else Color.White")
crosshair.write_text(c, encoding="utf-8")

graphics = SCREENS / "BLGraphicsSettingsScreen.kt"
g = graphics.read_text(encoding="utf-8")
g = g.replace(".background(Color(0xFF080A0D))", ".background(Color(0xFF0B0E13))")
g = g.replace("Color(0xFFADB6C1)", "Color(0xFF9DA9B7)")
g = g.replace('background(if (selected) Color.White else Color(0xFF20252D), shape)',
              'background(if (selected) Color(0xFFD8F36A) else Color(0xFF202936), shape)')
g = g.replace('border(1.dp, if (selected) Color.White else Color(0xFF39414B), shape)',
              'border(1.dp, if (selected) Color(0xFFD8F36A) else Color(0xFF344152), shape)')
g = g.replace('color = if (selected) Color(0xFF090B0E) else Color.White',
              'color = if (selected) Color(0xFF151C0A) else Color.White')
graphics.write_text(g, encoding="utf-8")


# 7) Global clean-up across generated screens and dialogs: no blue cast, no old opaque charcoal cards.
color_count = 0
file_count = 0
blue_tokens = re.compile(r"Color\(0x([0-9A-Fa-f]{8})\)")
def neutralize_blue(match: re.Match[str]) -> str:
    global color_count
    token = match.group(1)
    if len(token) != 8:
        return match.group(0)
    red = int(token[2:4], 16) / 255.0
    green = int(token[4:6], 16) / 255.0
    blue = int(token[6:8], 16) / 255.0
    hue, saturation, _ = colorsys.rgb_to_hsv(red, green, blue)
    if not (0.50 <= hue <= 0.74 and saturation > 0.18):
        return match.group(0)
    luminance = 0.2126 * red + 0.7152 * green + 0.0722 * blue
    gray = max(0, min(255, round(luminance * 255)))
    color_count += 1
    v = f"{gray:02X}"
    return f"Color(0x{token[:2]}{v}{v}{v})"

for path in sorted(JAVA.rglob("*.kt")):
    if path in (HOME, DESIGN, NAV, MENU, DASH, AMBER_THEME, AMBER_UI, AMBER_DIALOGS):
        continue
    before = path.read_text(encoding="utf-8", errors="replace")
    after = before
    after = after.replace("Color(0xFF15171B)", "Color(0xFF171D26)")
    after = after.replace("Color(0xFF141414)", "Color(0xFF171D26)")
    after = after.replace("Color(0xFF20252D)", "Color(0xFF202936)")
    after = after.replace("Color(0xFF1F252D)", "Color(0xFF202936)")
    after = after.replace("Color(0xFF242A32)", "Color(0xFF202936)")
    after = after.replace("Color(0xFF080A0D)", "Color(0xFF0B0E13)")
    after = after.replace("Color(0xFF08090B)", "Color(0xFF0B0E13)")
    after = after.replace("Color(0xFFADB6C1)", "Color(0xFF9DA9B7)")
    after = after.replace("BOUNTY CLIENT", "New World Craft")
    after = after.replace("BOUNTY LAUNCHER", "New World Craft")
    after = after.replace("BOUNTY HUD", "NWC HUD")
    after = blue_tokens.sub(neutralize_blue, after)
    if after != before:
        path.write_text(after, encoding="utf-8")
        file_count += 1

# Remove old background treatment from the Home template too.
home = HOME.read_text(encoding="utf-8")
home = home.replace("Brush.verticalGradient(\n                    0f to Color(0x16000000),\n                    0.48f to Color(0x08000000),\n                    1f to Color(0x42000000)\n                )", "Color(0xFF0B0E13)")
HOME.write_text(home, encoding="utf-8")


# 8) Static verification of the full new identity and controls.
design_check = DESIGN.read_text(encoding="utf-8")
for token in (
    "object NWCColors",
    "val Accent = Color(0xFFD8F36A)",
    "fun Modifier.blLiquidGlass(",
    "fun Modifier.blHomeGlass(",
    "fun BLSectionHeader(",
):
    if token not in design_check:
        raise SystemExit("NWC design-system verification failed: " + token)

home_check = HOME.read_text(encoding="utf-8")
for token in (
    '"New World Craft"',
    '"БЫСТРЫЙ ДОСТУП"',
    'NWCHomeActionTile',
    'onRestoreGame',
    'R.drawable.bl_client_icon',
):
    if token not in home_check:
        raise SystemExit("NWC Home identity/action verification failed: " + token)

nav_check = NAV.read_text(encoding="utf-8")
for token in ('"НАВИГАЦИЯ  •  1–0"', "Key.One", "Key.Zero", ".focusable()"):
    if token not in nav_check:
        raise SystemExit("NWC keyboard navigation verification failed: " + token)

menu_check = MENU.read_text(encoding="utf-8")
for token in (
    'Text("NEW WORLD"',
    'Key.One -> BMenuPage.HOME',
    'Key.Five -> BMenuPage.SESSION',
    'Key.Escape',
    'BMenuNavItem(',
    'BMenuAction("Выйти из Minecraft"',
    'R.drawable.bl_client_icon',
):
    if token not in menu_check:
        raise SystemExit("NWC in-game menu verification failed: " + token)
if "HomeVideoLayer(" in menu_check:
    raise SystemExit("Background video is still rendered inside NWC BL-Menu.")

dashboard_check = DASH.read_text(encoding="utf-8")
if re.search(r"(?m)^\s+HomeBackground\(", dashboard_check):
    raise SystemExit("Home wallpaper rendering still exists in DashboardScreen.")
if "LocalGlassBackdrop provides null" not in dashboard_check:
    raise SystemExit("NWC dashboard is still exposing a blurred wallpaper backdrop.")

amber_check = AMBER_THEME.read_text(encoding="utf-8")
if "Color(0xFFD8F36A)" not in amber_check:
    raise SystemExit("NWC accent is missing from dialog palette.")

print("NWC 1.2.02 Neo interface pass applied.")
print("Visual system: matte graphite, lime accent, new typography, solid cards and high-contrast controls.")
print("Home: retained existing NWC actions and existing app icon; added keyboard/touch-friendly sizing.")
print("Navigation: indexed 1–0 shortcuts, Escape close, focusable navigation items.")
print("In-game BL-Menu: rebuilt as a two-column command centre with large touch targets and 1–5/Esc keys.")
print("Dialogs/buttons: updated shared Amber palette and focusable 48dp minimum action targets.")
print("Background images/video removed from launcher and in-game menu; old app icon kept.")
print(f"Neutralized {color_count} saturated blue tokens; refreshed {file_count} additional Kotlin files.")
print("All static checks passed.")
