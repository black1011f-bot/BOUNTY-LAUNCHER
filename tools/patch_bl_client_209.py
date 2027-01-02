#!/usr/bin/env python3
"""NWC 1.2.05 LUMINA: reference-driven liquid-glass UI rebuild for all launcher screens."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
SCREENS = JAVA / "ui/screens"
DIALOGS = JAVA / "ui/dialogs"
COMPONENTS = JAVA / "ui/components"
THEME = JAVA / "ui/theme"
HOME = SCREENS / "BLHomeScene.kt"
DESIGN = SCREENS / "BLDesignSystem.kt"
NAV = SCREENS / "BLLauncherChrome.kt"
VERSIONS = SCREENS / "BLVersionsScreen.kt"
DASHBOARD = SCREENS / "DashboardScreen.kt"
FPS = SCREENS / "BLFpsSettingsScreen.kt"
FEATURES = SCREENS / "BLFeaturesScreen.kt"
STRETCH = SCREENS / "BLStretchSettingsScreen.kt"
CROSSHAIR = SCREENS / "BLCrosshairSettingsScreen.kt"
GRAPHICS = SCREENS / "BLGraphicsSettingsScreen.kt"
SETTINGS = SCREENS / "SettingsScreen.kt"
ACCOUNTS = SCREENS / "AccountsScreen.kt"
MODS = SCREENS / "ModsScreen.kt"
MOD_DETAIL = SCREENS / "ModDetailPopup.kt"
EDIT_INSTANCE = DIALOGS / "NuxEditInstanceDialog.kt"
DOWNLOAD_DIALOG = DIALOGS / "NuxDownloadProgressDialog.kt"
GAME_LOADING = COMPONENTS / "GameLoadingOverlay.kt"
AMBER_THEME = THEME / "AmberTheme.kt"
AMBER_UI = THEME / "AmberUi.kt"
VERSION_FILE = ROOT / "BL_CLIENT_VERSION"
ROOT_VERSION = ROOT / "VERSION"
GRADLE = APP / "build.gradle.kts"

required = [APP, JAVA, SCREENS, HOME, DESIGN, NAV, VERSIONS, DASHBOARD, FPS,
            FEATURES, STRETCH, CROSSHAIR, GRAPHICS, SETTINGS, ACCOUNTS, MODS,
            MOD_DETAIL, EDIT_INSTANCE, DOWNLOAD_DIALOG, GAME_LOADING,
            AMBER_THEME, AMBER_UI, VERSION_FILE, GRADLE]
for path in required:
    if not path.exists():
        raise SystemExit("Required LUMINA source is missing: " + str(path))

def add_import(source: str, package: str) -> str:
    line = "import " + package
    if line not in source:
        idx = source.find("\n")
        if idx < 0:
            raise SystemExit("Malformed Kotlin source while adding " + line)
        source = source[:idx + 1] + "\n" + line + "\n" + source[idx + 1:]
    return source

def matching_brace(source: str, opening: int) -> int:
    depth = 0
    i = opening
    quote = None
    triple = False
    escaped = False
    line_comment = False
    block_comment = False
    while i < len(source):
        if line_comment:
            if source[i] == "\n":
                line_comment = False
            i += 1
            continue
        if block_comment:
            if source.startswith("*/", i):
                block_comment = False
                i += 2
            else:
                i += 1
            continue
        if quote is not None:
            if triple:
                if source.startswith('"""', i):
                    quote = None
                    triple = False
                    i += 3
                else:
                    i += 1
                continue
            ch = source[i]
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
            i += 1
            continue
        if source.startswith("//", i):
            line_comment = True
            i += 2
            continue
        if source.startswith("/*", i):
            block_comment = True
            i += 2
            continue
        if source.startswith('"""', i):
            quote = '"'
            triple = True
            i += 3
            continue
        ch = source[i]
        if ch in ('"', "'"):
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise SystemExit("Could not match Kotlin braces.")


def matching_paren(source: str, opening: int) -> int:
    pairs = {"(": ")", "[": "]", "{": "}"}
    closing = {v: k for k, v in pairs.items()}
    stack = [pairs[source[opening]]]
    i = opening + 1
    quote = None
    triple = False
    escaped = False
    line_comment = False
    block_comment = False
    while i < len(source):
        if line_comment:
            if source[i] == "\n":
                line_comment = False
            i += 1
            continue
        if block_comment:
            if source.startswith("*/", i):
                block_comment = False
                i += 2
            else:
                i += 1
            continue
        if quote is not None:
            if triple:
                if source.startswith('"""', i):
                    quote = None
                    triple = False
                    i += 3
                else:
                    i += 1
                continue
            ch = source[i]
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
            i += 1
            continue
        if source.startswith("//", i):
            line_comment = True
            i += 2
            continue
        if source.startswith("/*", i):
            block_comment = True
            i += 2
            continue
        if source.startswith('"""', i):
            quote = '"'
            triple = True
            i += 3
            continue
        ch = source[i]
        if ch in ('"', "'"):
            quote = ch
        elif ch in pairs:
            stack.append(pairs[ch])
        elif ch in closing:
            if not stack or ch != stack[-1]:
                raise SystemExit("Mismatched Kotlin delimiter while replacing a composable call.")
            stack.pop()
            if not stack:
                return i
        i += 1
    raise SystemExit("Could not match composable call parentheses.")


def replace_kotlin_calls(source: str, name: str, replacement: str):
    marker = name + "("
    count = 0
    cursor = 0
    while True:
        index = source.find(marker, cursor)
        if index < 0:
            break
        if index > 0 and (source[index - 1].isalnum() or source[index - 1] in "._"):
            cursor = index + len(marker)
            continue
        opening = index + len(name)
        close = matching_paren(source, opening)
        source = source[:index] + replacement + source[close + 1:]
        cursor = index + len(replacement)
        count += 1
    return source, count

def replace_function_body(source: str, name: str, body: str) -> str:
    marker = "fun " + name + "("
    start = source.find(marker)
    if start < 0:
        raise SystemExit("Required composable missing: " + name)
    sig_end = source.find(") {", start)
    if sig_end < 0:
        raise SystemExit("Could not locate function body for " + name)
    opening = sig_end + 2
    close = matching_brace(source, opening)
    return source[:opening] + body + source[close:]

# -----------------------------------------------------------------------------
# Global visual system: cobalt / periwinkle glass, violet action color, native art.
# No user photo, wallpaper bitmap, GIF or video is used.
# -----------------------------------------------------------------------------
DESIGN_SOURCE = r'''package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.Canvas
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
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

object NWCColors {
    val Background = Color(0xFF142B79)
    val BackgroundDeep = Color(0xFF0D1D59)
    val BackgroundSoft = Color(0xFF24439C)
    val Rail = Color(0xA52A459E)
    val Surface = Color(0xA45E70C6)
    val SurfaceRaised = Color(0xB96E7BD0)
    val SurfaceActive = Color(0xD46D59F5)
    val Border = Color(0x80FFFFFF)
    val BorderStrong = Color(0xD9FFFFFF)
    val Accent = Color(0xFF936BFF)
    val AccentSoft = Color(0xFFF2EAFF)
    val AccentSecondary = Color(0xFF79B6FF)
    val AccentDark = Color(0xFF28175F)
    val Text = Color(0xFFFFFFFF)
    val Muted = Color(0xFFE0E5FF)
    val Danger = Color(0xFFFF7088)
    val Success = Color(0xFF75E8DD)
    val Track = Color(0x997D89D7)
}

/** The background is generated with Compose primitives; it deliberately contains no imported image. */
@Composable
fun NWCGeneratedBackdrop(modifier: Modifier = Modifier) {
    Canvas(modifier = modifier.fillMaxSize()) {
        val w = size.width
        val h = size.height
        drawRect(
            Brush.linearGradient(
                listOf(Color(0xFF17317F), Color(0xFF2D53B8), Color(0xFF39307E), Color(0xFF172E78)),
                start = Offset(0f, 0f),
                end = Offset(w, h)
            )
        )
        val glow = minOf(w, h) * 0.78f
        drawCircle(
            Brush.radialGradient(
                listOf(Color(0x806DA9FF), Color(0x3B688CFF), Color.Transparent),
                center = Offset(w * 0.08f, h * 0.12f),
                radius = glow
            ),
            center = Offset(w * 0.08f, h * 0.12f),
            radius = glow
        )
        drawCircle(
            Brush.radialGradient(
                listOf(Color(0x806C56D9), Color(0x356A63D7), Color.Transparent),
                center = Offset(w * 0.92f, h * 0.92f),
                radius = glow * 1.20f
            ),
            center = Offset(w * 0.92f, h * 0.92f),
            radius = glow * 1.20f
        )
        drawCircle(
            Brush.radialGradient(
                listOf(Color(0x4C8DC8FF), Color.Transparent),
                center = Offset(w * 0.72f, h * 0.18f),
                radius = glow * 0.55f
            ),
            center = Offset(w * 0.72f, h * 0.18f),
            radius = glow * 0.55f
        )
        val line = Color(0x1FFFFFFF)
        val step = 44.dp.toPx()
        var x = -h
        while (x < w + h) {
            drawLine(line, Offset(x, 0f), Offset(x + h * 0.75f, h), strokeWidth = 0.7.dp.toPx())
            x += step
        }
        // Soft bokeh and petal-like marks keep the native background alive without photos.
        for (i in 0 until 34) {
            val px = ((i * 97 + 31) % 997) / 997f * w
            val py = ((i * 163 + 71) % 991) / 991f * h
            val r = (2 + (i % 5) * 1.3f).dp.toPx()
            val tint = if (i % 3 == 0) Color(0x40F4EFFF) else Color(0x357FB5FF)
            drawCircle(tint, radius = r, center = Offset(px, py))
        }
        drawLine(Color(0x35FFFFFF), Offset(w * 0.04f, h * 0.79f), Offset(w * 0.33f, h * 0.95f),
            strokeWidth = 1.1.dp.toPx())
        drawLine(Color(0x2FBDD1FF), Offset(w * 0.69f, h * 0.04f), Offset(w * 0.98f, h * 0.24f),
            strokeWidth = 1.dp.toPx())
    }
}

/** Grass block glyph drawn with vector paths, so the APK needs no external icon image. */
@Composable
fun NWCGrassBlockIcon(modifier: Modifier = Modifier) {
    Canvas(modifier = modifier) {
        val w = size.width
        val h = size.height
        val top = Path().apply {
            moveTo(w * 0.50f, h * 0.02f)
            lineTo(w * 0.96f, h * 0.26f)
            lineTo(w * 0.50f, h * 0.50f)
            lineTo(w * 0.04f, h * 0.26f)
            close()
        }
        val left = Path().apply {
            moveTo(w * 0.04f, h * 0.26f)
            lineTo(w * 0.50f, h * 0.50f)
            lineTo(w * 0.50f, h * 0.98f)
            lineTo(w * 0.04f, h * 0.73f)
            close()
        }
        val right = Path().apply {
            moveTo(w * 0.50f, h * 0.50f)
            lineTo(w * 0.96f, h * 0.26f)
            lineTo(w * 0.96f, h * 0.73f)
            lineTo(w * 0.50f, h * 0.98f)
            close()
        }
        drawPath(left, Color(0xFF81502F))
        drawPath(right, Color(0xFF6E432C))
        drawPath(top, Color(0xFF6EB95D))
        val pixel = w * 0.11f
        drawRect(Color(0xFF9AD67C), Offset(w * 0.23f, h * 0.13f), Size(pixel, pixel * 0.65f))
        drawRect(Color(0xFF4F9B50), Offset(w * 0.61f, h * 0.12f), Size(pixel, pixel * 0.70f))
        drawRect(Color(0xFFB1784B), Offset(w * 0.18f, h * 0.45f), Size(pixel * 0.55f, pixel))
        drawRect(Color(0xFFB1784B), Offset(w * 0.69f, h * 0.62f), Size(pixel * 0.70f, pixel))
        drawRect(Color(0xFF4F3428), Offset(w * 0.28f, h * 0.68f), Size(pixel * 0.6f, pixel))
    }
}

/** Lightweight glass material. A translucent fill lets the generated backdrop remain visible. */
fun Modifier.blLiquidGlass(shape: Shape, selected: Boolean = false): Modifier {
    val fill = if (selected) {
        Brush.linearGradient(listOf(Color(0xD88C6CFF), Color(0xBF658BEF)))
    } else {
        Brush.linearGradient(listOf(Color(0xA86F85D8), Color(0x975C71C4)))
    }
    val edge = if (selected) NWCColors.BorderStrong else NWCColors.Border
    return shadow(if (selected) 12.dp else 5.dp, shape, clip = false)
        .clip(shape)
        .background(fill, shape)
        .border(if (selected) 1.5.dp else 1.dp, edge, shape)
}
fun Modifier.blHomeGlass(shape: Shape, selected: Boolean = false): Modifier = blLiquidGlass(shape, selected)

@Composable
fun BLBrandFont(content: @Composable () -> Unit) {
    CompositionLocalProvider(
        LocalTextStyle provides LocalTextStyle.current.copy(fontFamily = FontFamily.SansSerif)
    ) { content() }
}

@Composable
fun BLSectionHeader(
    title: String,
    subtitle: String,
    modifier: Modifier = Modifier,
    actionLabel: String? = null,
    onAction: (() -> Unit)? = null
) {
    Column(modifier.fillMaxWidth().blLiquidGlass(RoundedCornerShape(20.dp))
        .padding(horizontal = 17.dp, vertical = 13.dp), verticalArrangement = Arrangement.spacedBy(5.dp)) {
        Text("NEW WORLD CRAFT  /  MINECRAFT JAVA", color = NWCColors.AccentSoft,
            fontSize = 8.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.35.sp)
        Text(title, color = NWCColors.Text, fontSize = 24.sp, lineHeight = 28.sp,
            fontWeight = FontWeight.ExtraBold, maxLines = 2)
        Text(subtitle, color = NWCColors.Muted, fontSize = 10.sp, lineHeight = 14.sp, maxLines = 3)
        if (actionLabel != null && onAction != null) {
            OutlinedButton(
                onClick = onAction,
                modifier = Modifier.fillMaxWidth().heightIn(min = 46.dp),
                shape = RoundedCornerShape(14.dp),
                border = androidx.compose.foundation.BorderStroke(1.dp, NWCColors.BorderStrong),
                colors = ButtonDefaults.outlinedButtonColors(
                    containerColor = NWCColors.SurfaceRaised,
                    contentColor = NWCColors.Text
                )
            ) {
                Text(actionLabel, fontSize = 10.sp, fontWeight = FontWeight.Bold, maxLines = 1)
            }
        }
    }
}

@Composable
fun NWCSectionLabel(title: String, subtitle: String? = null, modifier: Modifier = Modifier) {
    Column(modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(3.dp)) {
        Text(title.uppercase(), color = NWCColors.AccentSoft, fontSize = 9.sp,
            fontWeight = FontWeight.ExtraBold, letterSpacing = 1.0.sp)
        if (!subtitle.isNullOrBlank()) {
            Text(subtitle, color = NWCColors.Muted, fontSize = 9.sp, lineHeight = 13.sp)
        }
    }
}
'''

HOME_HELPERS = r'''
@Composable
private fun LuminaHeaderAction(icon: androidx.compose.ui.graphics.vector.ImageVector, label: String, onClick: () -> Unit) {
    Row(
        Modifier.clip(RoundedCornerShape(50)).blLiquidGlass(RoundedCornerShape(50))
            .clickable(onClick = onClick).padding(horizontal = 10.dp, vertical = 7.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(5.dp)
    ) {
        Icon(icon, contentDescription = label, tint = NWCColors.Text, modifier = Modifier.size(16.dp))
        Text(label, color = NWCColors.Text, fontSize = 8.sp, fontWeight = FontWeight.Bold)
    }
}

@Composable
private fun LuminaIconButton(icon: androidx.compose.ui.graphics.vector.ImageVector, label: String, onClick: () -> Unit) {
    Box(
        Modifier.size(38.dp).clip(RoundedCornerShape(50)).blLiquidGlass(RoundedCornerShape(50))
            .clickable(onClick = onClick),
        contentAlignment = Alignment.Center
    ) {
        Icon(icon, contentDescription = label, tint = NWCColors.Text, modifier = Modifier.size(18.dp))
    }
}

@Composable
private fun LuminaActionRow(
    title: String,
    subtitle: String,
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
    onClick: () -> Unit
) {
    Row(
        modifier.fillMaxWidth().heightIn(min = 56.dp).clip(RoundedCornerShape(17.dp))
            .blLiquidGlass(RoundedCornerShape(17.dp))
            .clickable(enabled = enabled, onClick = onClick)
            .padding(horizontal = 12.dp, vertical = 8.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        Box(Modifier.size(36.dp).clip(RoundedCornerShape(12.dp))
            .background(Color(0x457A94EC)), contentAlignment = Alignment.Center) {
            Icon(icon, contentDescription = null, tint = NWCColors.Text, modifier = Modifier.size(20.dp))
        }
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(title, color = NWCColors.Text, fontSize = 10.sp, fontWeight = FontWeight.ExtraBold, maxLines = 1)
            Text(subtitle, color = NWCColors.Muted, fontSize = 8.sp, maxLines = 1,
                overflow = TextOverflow.Ellipsis)
        }
        Icon(Icons.Outlined.ChevronRight, null, tint = NWCColors.Text, modifier = Modifier.size(19.dp))
    }
}

@Composable
private fun LuminaFeatureTile(
    title: String,
    subtitle: String,
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    modifier: Modifier = Modifier,
    onClick: () -> Unit
) {
    Row(
        modifier.fillMaxWidth().heightIn(min = 62.dp).clip(RoundedCornerShape(18.dp))
            .blLiquidGlass(RoundedCornerShape(18.dp))
            .clickable(onClick = onClick)
            .padding(horizontal = 12.dp, vertical = 9.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        Box(Modifier.size(42.dp).clip(RoundedCornerShape(13.dp))
            .background(Color(0x4C9A80FF)), contentAlignment = Alignment.Center) {
            Icon(icon, null, tint = NWCColors.AccentSoft, modifier = Modifier.size(22.dp))
        }
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(title, color = NWCColors.Text, fontSize = 11.sp, fontWeight = FontWeight.Black)
            Text(subtitle, color = NWCColors.Muted, fontSize = 8.sp, lineHeight = 11.sp,
                maxLines = 2, overflow = TextOverflow.Ellipsis)
        }
        Icon(Icons.Outlined.ChevronRight, null, tint = NWCColors.Text, modifier = Modifier.size(18.dp))
    }
}

@Composable
private fun LuminaPlayButton(title: String, subtitle: String, enabled: Boolean, onClick: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().heightIn(min = 68.dp).clip(RoundedCornerShape(22.dp))
            .background(Brush.linearGradient(listOf(Color(0xFF9B71FF), Color(0xFF618DFF))))
            .border(1.7.dp, Color(0xFFEFEAFF), RoundedCornerShape(22.dp))
            .clickable(enabled = enabled, onClick = onClick)
            .padding(horizontal = 19.dp, vertical = 10.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Icon(Icons.Outlined.PlayArrow, null, tint = Color.White, modifier = Modifier.size(30.dp))
        Spacer(Modifier.width(10.dp))
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(title, color = Color.White, fontSize = 18.sp, fontWeight = FontWeight.Black)
            Text(subtitle, color = Color(0xFFF0EAFF), fontSize = 8.sp, fontWeight = FontWeight.Medium)
        }
        Icon(Icons.Outlined.ChevronRight, null, tint = Color.White, modifier = Modifier.size(24.dp))
    }
}

@Composable
private fun LuminaBottomNav(
    onVersions: () -> Unit,
    onManagement: () -> Unit,
    onStretch: () -> Unit,
    onFeatures: () -> Unit,
    onFps: () -> Unit,
    onMods: () -> Unit,
    onAccounts: () -> Unit,
    onSettings: () -> Unit,
    onCrosshair: () -> Unit
) {
    var expanded by rememberSaveable { mutableStateOf(false) }
    Row(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(23.dp))
            .blLiquidGlass(RoundedCornerShape(23.dp))
            .padding(horizontal = 7.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(6.dp)
    ) {
        LuminaBottomTab("Главная", Icons.Outlined.Home, true, Modifier.weight(1f)) {}
        Box(Modifier.weight(1f)) {
            LuminaBottomTab("Другое", Icons.Outlined.GridView, false, Modifier.fillMaxWidth()) {
                expanded = true
            }
            DropdownMenu(expanded = expanded, onDismissRequest = { expanded = false },
                modifier = Modifier.background(NWCColors.Background)) {
                val choices = listOf(
                    "Версии Minecraft" to onVersions,
                    "Управление" to onManagement,
                    "BL-Features" to onFeatures,
                    "FPS" to onFps,
                    "Моды и контент" to onMods,
                    "Прицел" to onCrosshair,
                    "Аккаунты" to onAccounts,
                    "Настройки" to onSettings
                )
                choices.forEach { (label, action) ->
                    DropdownMenuItem(
                        text = { Text(label, color = NWCColors.Text, fontSize = 10.sp) },
                        onClick = { expanded = false; action() }
                    )
                }
            }
        }
        LuminaBottomTab("Растяг", Icons.Outlined.AspectRatio, false, Modifier.weight(1f), onStretch)
    }
}

@Composable
private fun LuminaBottomTab(
    title: String,
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    selected: Boolean,
    modifier: Modifier = Modifier,
    onClick: () -> Unit
) {
    Row(
        modifier.heightIn(min = 42.dp).clip(RoundedCornerShape(15.dp))
            .background(if (selected) Color(0x665B54CA) else Color.Transparent)
            .clickable(onClick = onClick).padding(horizontal = 9.dp, vertical = 7.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.Center
    ) {
        Icon(icon, null, tint = if (selected) NWCColors.AccentSoft else NWCColors.Text, modifier = Modifier.size(17.dp))
        Spacer(Modifier.width(5.dp))
        Text(title, color = if (selected) NWCColors.AccentSoft else NWCColors.Text,
            fontSize = 8.sp, fontWeight = FontWeight.Bold, maxLines = 1)
    }
}
'''

HOME_BODY = r'''{
    @Suppress("UNUSED_VARIABLE")
    val retained = listOf(showSkin, skinScale, rendererLabel, onOpenHelp)
    BoxWithConstraints(modifier.fillMaxSize()) {
        val compact = maxWidth < 760.dp || maxHeight < 510.dp
        NWCGeneratedBackdrop(Modifier.fillMaxSize())
        Column(
            Modifier.fillMaxSize().padding(
                start = 10.dp + startInset,
                end = 10.dp + endInset,
                top = 10.dp,
                bottom = 8.dp
            ),
            verticalArrangement = Arrangement.spacedBy(9.dp)
        ) {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Image(
                    painterResource(com.israadev.nuxlauncher.R.drawable.bl_client_icon),
                    contentDescription = "New World Craft",
                    contentScale = ContentScale.Crop,
                    modifier = Modifier.size(if (compact) 38.dp else 48.dp)
                        .clip(RoundedCornerShape(14.dp))
                        .border(1.dp, NWCColors.BorderStrong, RoundedCornerShape(14.dp))
                )
                Spacer(Modifier.width(10.dp))
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(1.dp)) {
                    Text("New World Craft", color = NWCColors.Text,
                        fontSize = if (compact) 15.sp else 20.sp,
                        fontWeight = FontWeight.Black, letterSpacing = 0.1.sp)
                    Text("Играй. Настраивай. Наслаждайся.", color = NWCColors.Muted,
                        fontSize = if (compact) 8.sp else 10.sp, maxLines = 1)
                }
                LuminaHeaderAction(Icons.Outlined.Verified, "1.2.05") { onOpenAbout() }
                Spacer(Modifier.width(6.dp))
                LuminaIconButton(Icons.Outlined.Settings, "Настройки") { onNavigate("settings") }
                Spacer(Modifier.width(6.dp))
                LuminaIconButton(Icons.Outlined.NotificationsNone, "Уведомления") { onOpenHelp() }
            }

            if (compact) {
                Column(
                    Modifier.weight(1f).fillMaxWidth().verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Row(
                        Modifier.fillMaxWidth().clip(RoundedCornerShape(20.dp))
                            .blLiquidGlass(RoundedCornerShape(20.dp)).padding(11.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        NWCGrassBlockIcon(Modifier.size(42.dp))
                        Spacer(Modifier.width(9.dp))
                        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                            Text("Версия игры", color = NWCColors.Muted, fontSize = 8.sp)
                            Text(instance?.mcVersion ?: "Выбери сборку", color = NWCColors.Text,
                                fontSize = 15.sp, fontWeight = FontWeight.Black, maxLines = 1)
                            Text(instance?.loader?.uppercase() ?: "Minecraft Java Edition",
                                color = NWCColors.Muted, fontSize = 8.sp, maxLines = 1)
                        }
                        LuminaIconButton(Icons.Outlined.ExpandMore, "Выбрать версию") { onPickInstance() }
                    }
                    LuminaActionRow("Восстановить игру", "Проверка и ремонт файлов",
                        Icons.Outlined.Restore, enabled = instance != null) { onRestoreGame() }
                    LuminaActionRow("Моды и контент", "Моды, шейдеры, ресурсы и миры",
                        Icons.Outlined.Extension) { onNavigate("mods") }
                    LuminaPlayButton(
                        if (instance == null) "Выбрать сборку" else "Играть",
                        if (instance == null) "Сначала выбери версию Minecraft" else "Запустить Minecraft Java",
                        enabled = true
                    ) { if (instance == null) onPickInstance() else onPlay() }
                    LuminaFeatureTile("BL-Features", "Дополнительные игровые функции",
                        Icons.Outlined.AutoAwesome) { onNavigate("features") }
                    LuminaFeatureTile("FPS", "Мониторинг и оптимизация",
                        Icons.Outlined.Speed) { onNavigate("fps") }
                    LuminaFeatureTile("Скины и профиль",
                        if (account == null) "Войти или создать аккаунт" else "Аккаунт подключён",
                        Icons.Outlined.Person) { onNavigate("accounts") }
                }
            } else {
                Row(Modifier.weight(1f).fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    Column(Modifier.weight(1.42f).fillMaxHeight(), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                        Row(
                            Modifier.fillMaxWidth().clip(RoundedCornerShape(22.dp))
                                .blLiquidGlass(RoundedCornerShape(22.dp)).padding(horizontal = 14.dp, vertical = 12.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            NWCGrassBlockIcon(Modifier.size(54.dp))
                            Spacer(Modifier.width(12.dp))
                            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                                Text("Версия игры", color = NWCColors.Muted, fontSize = 9.sp, fontWeight = FontWeight.Bold)
                                Text(instance?.mcVersion ?: "Не выбрана", color = NWCColors.Text,
                                    fontSize = 21.sp, fontWeight = FontWeight.Black, maxLines = 1)
                                Text(
                                    if (instance == null) "Выбери версию Minecraft" else
                                        instance.loader.uppercase() + "  •  " +
                                            (if (instance.isDownloaded) "Установлена" else "Требует установки"),
                                    color = NWCColors.Muted, fontSize = 9.sp, maxLines = 1,
                                    overflow = TextOverflow.Ellipsis
                                )
                            }
                            LuminaHeaderAction(Icons.Outlined.ExpandMore, "Выбрать версию") { onPickInstance() }
                            Spacer(Modifier.width(5.dp))
                            LuminaIconButton(Icons.Outlined.Edit, "Изменить сборку") { onEditInstance() }
                        }
                        LuminaActionRow("Восстановить игру", "Загрузить резервную копию или проверить файлы",
                            Icons.Outlined.Restore, enabled = instance != null) { onRestoreGame() }
                        LuminaActionRow("Моды и контент", "Добавляй моды, ресурсы, шейдеры и миры",
                            Icons.Outlined.Extension) { onNavigate("mods") }
                        Spacer(Modifier.weight(1f))
                        LuminaPlayButton(
                            if (instance == null) "Выбрать сборку" else "Играть",
                            if (instance == null) "Выбери установленную версию или создай новую" else
                                if (isReady) "Minecraft Java Edition готова к запуску" else "Подготовить и запустить игру",
                            enabled = true
                        ) { if (instance == null) onPickInstance() else onPlay() }
                        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                            Text(if (account == null) "АККАУНТ НЕ ПОДКЛЮЧЁН" else "АККАУНТ ПОДКЛЮЧЁН",
                                color = if (account == null) NWCColors.Muted else NWCColors.Success,
                                fontSize = 8.sp, fontWeight = FontWeight.Bold)
                            Spacer(Modifier.weight(1f))
                            Text("JAVA  •  ARM64", color = NWCColors.Muted, fontSize = 8.sp)
                        }
                    }
                    Column(Modifier.weight(0.94f).fillMaxHeight(), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                        LuminaFeatureTile("BL-Features", "Новые функции и возможности",
                            Icons.Outlined.AutoAwesome, Modifier.weight(1f)) { onNavigate("features") }
                        LuminaFeatureTile("FPS", "Мониторинг и оптимизация",
                            Icons.Outlined.Speed, Modifier.weight(1f)) { onNavigate("fps") }
                        LuminaFeatureTile("Скины", "Настрой свой стиль персонажа",
                            Icons.Outlined.Person, Modifier.weight(1f)) { onNavigate("accounts") }
                    }
                }
            }

            LuminaBottomNav(
                onVersions = { onNavigate("versions") },
                onManagement = { onNavigate("gui_editor") },
                onStretch = { onNavigate("stretch") },
                onFeatures = { onNavigate("features") },
                onFps = { onNavigate("fps") },
                onMods = { onNavigate("mods") },
                onAccounts = { onNavigate("accounts") },
                onSettings = { onNavigate("settings") },
                onCrosshair = { onNavigate("crosshair") }
            )
        }
    }
}'''

VERSIONS_SOURCE = r'''package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Add
import androidx.compose.material.icons.outlined.ArrowBack
import androidx.compose.material.icons.outlined.CheckCircle
import androidx.compose.material.icons.outlined.DeleteOutline
import androidx.compose.material.icons.outlined.MoreVert
import androidx.compose.material.icons.outlined.Download
import androidx.compose.material.icons.outlined.Edit
import androidx.compose.material.icons.outlined.FilterList
import androidx.compose.material.icons.outlined.Search
import androidx.compose.material.icons.outlined.ViewInAr
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.Icon
import androidx.compose.material3.OutlinedButton
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.core.models.Instance

@Composable
fun BLVersionsPage(
    instances: List<Instance>,
    selectedId: String?,
    onSelect: (Instance) -> Unit,
    onCreate: () -> Unit,
    onEdit: (Instance) -> Unit,
    onPlay: (Instance) -> Unit,
    onDelete: (Instance) -> Unit,
    onNavigateBack: () -> Unit = {},
    modifier: Modifier = Modifier
) {
    var query by rememberSaveable { mutableStateOf("") }
    var filter by rememberSaveable { mutableStateOf("ВСЕ") }
    var filterExpanded by remember { mutableStateOf(false) }
    var menuFor by remember { mutableStateOf<String?>(null) }
    val filtered = remember(instances, query, filter) {
        instances.filter { item ->
            val matches = query.isBlank() || item.name.contains(query, true) ||
                item.mcVersion.contains(query, true) || item.loader.contains(query, true)
            val filterMatches = when (filter) {
                "УСТАНОВЛЕНЫ" -> item.isDownloaded
                "ОЖИДАЮТ" -> !item.isDownloaded
                else -> true
            }
            matches && filterMatches
        }.sortedWith(compareByDescending<Instance> { it.isDownloaded }.thenBy { it.mcVersion })
    }

    BoxWithConstraints(modifier.fillMaxSize()) {
        val compact = maxWidth < 760.dp || maxHeight < 520.dp
        NWCGeneratedBackdrop(Modifier.fillMaxSize())
        Column(Modifier.fillMaxSize().padding(
            horizontal = if (compact) 10.dp else 18.dp,
            vertical = if (compact) 9.dp else 14.dp
        ), verticalArrangement = Arrangement.spacedBy(9.dp)) {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Box(Modifier.size(42.dp).clip(RoundedCornerShape(14.dp))
                    .blLiquidGlass(RoundedCornerShape(14.dp)).clickable(onClick = onNavigateBack),
                    contentAlignment = Alignment.Center) {
                    Icon(Icons.Outlined.ArrowBack, "Назад", tint = NWCColors.Text)
                }
                Spacer(Modifier.width(10.dp))
                NWCGrassBlockIcon(Modifier.size(42.dp))
                Spacer(Modifier.width(9.dp))
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(1.dp)) {
                    Text("New World Craft", color = NWCColors.Text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                    Text("Версии Minecraft", color = NWCColors.Text,
                        fontSize = if (compact) 15.sp else 21.sp, fontWeight = FontWeight.Black)
                    if (!compact) Text("Выбирай версию игры и начинай играть", color = NWCColors.Muted, fontSize = 9.sp)
                }
                Box {
                    OutlinedButton(
                        onClick = { filterExpanded = true },
                        shape = RoundedCornerShape(50),
                        border = androidx.compose.foundation.BorderStroke(1.dp, NWCColors.BorderStrong),
                        colors = ButtonDefaults.outlinedButtonColors(
                            containerColor = NWCColors.Surface,
                            contentColor = NWCColors.Text
                        ),
                        contentPadding = PaddingValues(horizontal = 12.dp, vertical = 7.dp)
                    ) {
                        Icon(Icons.Outlined.FilterList, null, modifier = Modifier.size(15.dp))
                        Spacer(Modifier.width(5.dp))
                        Text("Фильтр", fontSize = 9.sp, fontWeight = FontWeight.Bold)
                    }
                    DropdownMenu(expanded = filterExpanded, onDismissRequest = { filterExpanded = false }) {
                        listOf("ВСЕ", "УСТАНОВЛЕНЫ", "ОЖИДАЮТ").forEach { value ->
                            DropdownMenuItem(
                                text = { Text(value, color = NWCColors.Text, fontSize = 9.sp) },
                                onClick = { filter = value; filterExpanded = false }
                            )
                        }
                    }
                }
                Spacer(Modifier.width(6.dp))
                Button(
                    onClick = onCreate,
                    shape = RoundedCornerShape(50),
                    colors = ButtonDefaults.buttonColors(
                        containerColor = NWCColors.Accent,
                        contentColor = NWCColors.Text
                    ),
                    contentPadding = PaddingValues(horizontal = 12.dp, vertical = 8.dp)
                ) {
                    Icon(Icons.Outlined.Add, null, modifier = Modifier.size(15.dp))
                    if (!compact) {
                        Spacer(Modifier.width(4.dp))
                        Text("Новая версия", fontSize = 9.sp, fontWeight = FontWeight.Bold)
                    }
                }
            }

            Row(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp))
                    .blLiquidGlass(RoundedCornerShape(16.dp))
                    .padding(horizontal = 12.dp, vertical = 9.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Icon(Icons.Outlined.Search, null, tint = NWCColors.Text, modifier = Modifier.size(17.dp))
                Spacer(Modifier.width(8.dp))
                Box(Modifier.weight(1f)) {
                    if (query.isBlank()) Text("Поиск по версиям и сборкам...", color = NWCColors.Muted, fontSize = 9.sp)
                    BasicTextField(
                        value = query,
                        onValueChange = { query = it },
                        singleLine = true,
                        textStyle = TextStyle(color = NWCColors.Text, fontSize = 10.sp),
                        cursorBrush = androidx.compose.ui.graphics.SolidColor(NWCColors.AccentSoft),
                        modifier = Modifier.fillMaxWidth()
                    )
                }
                Text(filtered.size.toString() + " / " + instances.size, color = NWCColors.Muted,
                    fontSize = 8.sp, fontWeight = FontWeight.Bold)
            }

            if (filtered.isEmpty()) {
                Column(
                    Modifier.weight(1f).fillMaxWidth().clip(RoundedCornerShape(20.dp))
                        .blLiquidGlass(RoundedCornerShape(20.dp)).padding(20.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.Center
                ) {
                    Icon(Icons.Outlined.ViewInAr, null, tint = NWCColors.AccentSoft, modifier = Modifier.size(34.dp))
                    Text("Сборки не найдены", color = NWCColors.Text, fontSize = 15.sp, fontWeight = FontWeight.Bold)
                    Text("Создай новую версию Minecraft или измени фильтр.", color = NWCColors.Muted, fontSize = 9.sp)
                    Button(onClick = onCreate) { Text("Добавить версию", fontSize = 10.sp) }
                }
            } else {
                LazyColumn(
                    Modifier.weight(1f).fillMaxWidth(),
                    verticalArrangement = Arrangement.spacedBy(6.dp),
                    contentPadding = PaddingValues(bottom = 5.dp)
                ) {
                    items(filtered, key = { it.id }) { instance ->
                        val selected = instance.id == selectedId
                        Row(
                            Modifier.fillMaxWidth().heightIn(min = if (compact) 56.dp else 64.dp)
                                .clip(RoundedCornerShape(18.dp))
                                .blLiquidGlass(RoundedCornerShape(18.dp), selected)
                                .clickable { onSelect(instance) }
                                .padding(horizontal = 12.dp, vertical = 7.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            NWCGrassBlockIcon(Modifier.size(if (compact) 40.dp else 48.dp))
                            Spacer(Modifier.width(11.dp))
                            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                                Row(verticalAlignment = Alignment.CenterVertically) {
                                    Text(instance.mcVersion, color = NWCColors.Text, fontSize = 15.sp,
                                        fontWeight = FontWeight.Black, maxLines = 1)
                                    if (selected) {
                                        Spacer(Modifier.width(7.dp))
                                        Box(Modifier.clip(RoundedCornerShape(50))
                                            .background(Color(0x665A4DCC)).padding(horizontal = 7.dp, vertical = 3.dp)) {
                                            Text("Выбрана", color = NWCColors.AccentSoft,
                                                fontSize = 7.sp, fontWeight = FontWeight.Bold)
                                        }
                                    }
                                }
                                Text(
                                    instance.name + "  •  " + instance.loader.uppercase() + "  •  " +
                                        if (instance.isDownloaded) "Установлена" else "Не установлена",
                                    color = NWCColors.Muted, fontSize = 8.sp, maxLines = 1,
                                    overflow = TextOverflow.Ellipsis
                                )
                            }
                            val isInstalled = instance.isDownloaded
                            Button(
                                onClick = { onPlay(instance) },
                                shape = RoundedCornerShape(50),
                                colors = ButtonDefaults.buttonColors(
                                    containerColor = if (isInstalled) NWCColors.SurfaceRaised else NWCColors.Accent,
                                    contentColor = NWCColors.Text
                                ),
                                contentPadding = PaddingValues(horizontal = 10.dp, vertical = 7.dp)
                            ) {
                                Icon(if (isInstalled) Icons.Outlined.CheckCircle else Icons.Outlined.Download,
                                    null, modifier = Modifier.size(16.dp))
                                if (!compact) {
                                    Spacer(Modifier.width(4.dp))
                                    Text(if (isInstalled) "Играть" else "Установить",
                                        fontSize = 8.sp, fontWeight = FontWeight.Bold)
                                }
                            }
                            Spacer(Modifier.width(4.dp))
                            Box {
                                LuminaVersionMoreMenu(
                                    expanded = menuFor == instance.id,
                                    onDismiss = { menuFor = null },
                                    onEdit = { menuFor = null; onEdit(instance) },
                                    onDelete = { menuFor = null; onDelete(instance) }
                                ) { menuFor = instance.id }
                            }
                        }
                    }
                }
            }

            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                OutlinedButton(
                    onClick = onNavigateBack,
                    shape = RoundedCornerShape(50),
                    border = androidx.compose.foundation.BorderStroke(1.dp, NWCColors.BorderStrong),
                    colors = ButtonDefaults.outlinedButtonColors(
                        containerColor = NWCColors.Surface,
                        contentColor = NWCColors.Text
                    ),
                    contentPadding = PaddingValues(horizontal = 18.dp, vertical = 8.dp)
                ) {
                    Icon(Icons.Outlined.ArrowBack, null, modifier = Modifier.size(16.dp))
                    Spacer(Modifier.width(7.dp))
                    Text("Назад", fontSize = 10.sp, fontWeight = FontWeight.Bold)
                }
                Spacer(Modifier.weight(1f))
                Text("NWC  /  MINECRAFT JAVA", color = NWCColors.Muted,
                    fontSize = 7.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.1.sp)
            }
        }
    }
}

@Composable
private fun LuminaVersionMoreMenu(
    expanded: Boolean,
    onDismiss: () -> Unit,
    onEdit: () -> Unit,
    onDelete: () -> Unit,
    onOpen: () -> Unit
) {
    Box {
        Box(
            Modifier.size(34.dp).clip(RoundedCornerShape(50))
                .background(Color(0x477A8FE3)).clickable(onClick = onOpen),
            contentAlignment = Alignment.Center
        ) {
            Icon(Icons.Outlined.MoreVert, contentDescription = "Дополнительные действия", tint = NWCColors.Text)
        }
        DropdownMenu(expanded = expanded, onDismissRequest = onDismiss) {
            DropdownMenuItem(text = { Text("Изменить", color = NWCColors.Text, fontSize = 9.sp) }, onClick = onEdit)
            DropdownMenuItem(text = { Text("Удалить", color = NWCColors.Danger, fontSize = 9.sp) }, onClick = onDelete)
        }
    }
}
'''

# Rebuild the Home screen body using the existing callback contract (all actions remain live).
home = HOME.read_text(encoding="utf-8")
for package in (
    "androidx.compose.foundation.Canvas",
    "androidx.compose.foundation.rememberScrollState",
    "androidx.compose.foundation.verticalScroll",
    "androidx.compose.material3.DropdownMenu",
    "androidx.compose.material3.DropdownMenuItem",
    "androidx.compose.material.icons.outlined.*",
    "androidx.compose.ui.draw.clip",
    "androidx.compose.ui.draw.shadow",
    "androidx.compose.ui.graphics.Brush",
    "androidx.compose.ui.graphics.Color",
    "androidx.compose.ui.layout.ContentScale",
    "androidx.compose.ui.res.painterResource",
    "androidx.compose.ui.text.style.TextOverflow",
    "androidx.compose.runtime.saveable.rememberSaveable",
):
    home = add_import(home, package)
home = replace_function_body(home, "BLHomeScene", HOME_BODY)
if "private fun LuminaBottomNav(" not in home:
    home += "\n\n" + HOME_HELPERS
HOME.write_text(home, encoding="utf-8")

# Rebuild the versions registry to mirror the supplied version-list reference.
VERSIONS.write_text(VERSIONS_SOURCE, encoding="utf-8")

# Apply the LUMINA palette to older functional screens and dialogs that intentionally retain their
# original state machines, loaders, authentication and storage callbacks.
palette = {
    "0xFF0B0E13": "0xFF142B79", "0xFF0D1011": "0xFF142B79",
    "0xFF080B0C": "0xFF0D1D59", "0xFF050A14": "0xFF0D1D59",
    "0xFF080D18": "0xFF142B79", "0xFF111B2B": "0xFF24439C",
    "0xFF14191A": "0xFF24439C", "0xFF111516": "0xFF213B8D",
    "0xFF1B2021": "0xA45E70C6", "0xFF252B2B": "0xB96E7BD0",
    "0xFF3B2A23": "0xD46D59F5", "0xFF3A4140": "0x80FFFFFF",
    "0xFF6B5144": "0xD7D4FF", "0xFFF0784F": "0xFF936BFF",
    "0xFFFFC5A8": "0xFFF2EAFF", "0xFF23140F": "0xFF28175F",
    "0xFFF0E9DF": "0xFFFFFFFF", "0xFFB2A89C": "0xFFDCE3FF",
    "0xFFF06B63": "0xFFFF7088", "0xFF91C8B2": "0xFF79B6FF",
    "0xFF414947": "0xFF727DC5", "0xFF344152": "0x80FFFFFF",
    "0xFFD8F36A": "0xFF936BFF", "0xFFE7F8A8": "0xFFF2EAFF",
    "0xFF151C0A": "0xFF28175F", "0xFF536273": "0xFFB8C6F5",
    "0xFF9DA9B7": "0xFFDCE3FF", "0xFFBDEB82": "0xFF79B6FF",
    "0xFF78B8DE": "0xFF79B6FF", "0xFF0F1115": "0xFF142B79",
    "0xFF18171C": "0xFF1D347F", "0xFF101014": "0xFF142B79",
}
palette_pattern = re.compile("|".join(re.escape(k) for k in sorted(palette, key=len, reverse=True)))
restyled_files = 0
for path in JAVA.rglob("*.kt"):
    old = path.read_text(encoding="utf-8", errors="replace")
    new = palette_pattern.sub(lambda m: palette[m.group(0)], old)
    if new != old:
        path.write_text(new, encoding="utf-8")
        restyled_files += 1

# Reapply the canonical shared system after the token sweep.
DESIGN.write_text(DESIGN_SOURCE, encoding="utf-8")

# Amber surfaces are used by Accounts, Settings, Mods, Create Instance, profile and detail dialogs.
amber_theme = r'''package com.israadev.nuxlauncher.ui.theme

import androidx.compose.ui.graphics.Color

/** Shared NWC Lumina liquid-glass palette used by launcher pages and dialogs. */
object Amber {
    val Ink = Color(0xFF142B79)
    val Yellow = Color(0xFF936BFF)
    val YellowSoft = Color(0xFFDCCBFF)
    val YellowTint = Color(0x50936BFF)
    val Panel = Color(0xA45E70C6)
    val Glass = Color(0xA86C7BD2)
    val Fill = Color(0x457CA5FF)
    val Line = Color(0x80FFFFFF)
    val LineStrong = Color(0xD9FFFFFF)
    val Press = Color(0x55FFFFFF)
    val Text = Color(0xFFFFFFFF)
    val TextDim = Color(0xFFDCE3FF)
    val TextFaint = Color(0xFFB9C9F5)
    val Danger = Color(0xFFFF7088)
    val DangerSoft = Color(0xFFFFB5C2)
    val DangerTint = Color(0x45FF7088)
    val Good = Color(0xFF75E8DD)
}
'''
AMBER_THEME.write_text(amber_theme, encoding="utf-8")

amber_ui = AMBER_UI.read_text(encoding="utf-8")
amber_ui = amber_ui.replace(
    'AmberAccent("navy", "Navy", Color(0xFF1F3380), Color(0xFF8F99C0), Color(0xFFA9BDFF), Color(0xFF0F1A4D)),',
    'accentOf("dusk", "Лилово-синий", Color(0xFF8764F4), Color(0xFF5C91F5)),'
)
amber_ui = amber_ui.replace(
    'private var accentPreset by mutableStateOf(AMBER_ACCENTS.first())',
    'private var accentPreset by mutableStateOf(AMBER_ACCENTS.first())'
)
amber_ui = amber_ui.replace(
    'var style by mutableStateOf(AmberStyle.DEFAULT)',
    'var style by mutableStateOf(AmberStyle.LIQUID)'
)
amber_ui = amber_ui.replace('Color(0x85000000)', 'Color(0xA45E70C6)')
amber_ui = amber_ui.replace('Color(0x14FFFFFF)', 'Color(0x447CA5FF)')
amber_ui = amber_ui.replace('Color(0x24FFFFFF)', 'Color(0x5CFFFFFF)')
amber_ui = amber_ui.replace('Color(0x40FFFFFF)', 'Color(0xAFFFFFFF)')
amber_ui = amber_ui.replace('Color(0xD11B1720)', 'Color(0xB46C7BD2)')
amber_ui = amber_ui.replace('Color(0x3DFFFFFF)', 'Color(0x88FFFFFF)')
amber_ui = amber_ui.replace('Color(0xF2121217)', 'Color(0xD84D61B5)')
amber_ui = amber_ui.replace('val Text = Color(0xFFF4F3EE)', 'val Text = Color(0xFFFFFFFF)')
amber_ui = amber_ui.replace('val TextDim = Color(0xFFB9B5BC)', 'val TextDim = Color(0xFFDCE3FF)')
amber_ui = amber_ui.replace('Color(0xFF121115)', 'Color(0xFF142B79)')
AMBER_UI.write_text(amber_ui, encoding="utf-8")

# Tune feature-specific palettes to the same glass material and high-contrast violet control state.
fps_text = FPS.read_text(encoding="utf-8")
fps_text = re.sub(
    r"private object BLFpsGlass \{.*?\n\}",
    """private object BLFpsGlass {
    val Background = Color(0xFF142B79)
    val Panel = Color(0xA45E70C6)
    val Border = Color(0x80FFFFFF)
    val Primary = Color(0xFF936BFF)
    val Secondary = Color(0xFFDCE3FF)
    val Button = Color(0xB96E7BD0)
    val ButtonText = Color(0xFFFFFFFF)
}""",
    fps_text,
    count=1,
    flags=re.S
)
FPS.write_text(fps_text, encoding="utf-8")

features_text = FEATURES.read_text(encoding="utf-8")
features_text = re.sub(
    r"private object BLFeatureColors \{.*?\n\}",
    """private object BLFeatureColors {
    val Background = Color(0xFF142B79)
    val Card = Color(0xA45E70C6)
    val Nested = Color(0xB96E7BD0)
    val Border = Color(0x80FFFFFF)
    val Primary = Color(0xFFFFFFFF)
    val Secondary = Color(0xFFDCE3FF)
    val Button = Color(0xFF936BFF)
    val ButtonText = Color(0xFF28175F)
}""",
    features_text,
    count=1,
    flags=re.S
)
FEATURES.write_text(features_text, encoding="utf-8")

# These screens already own real config state; keep their view-model logic and synchronize the
# visual values with the reference glass surfaces and purple slider/selection controls.
for path in (STRETCH, CROSSHAIR, GRAPHICS, SETTINGS, ACCOUNTS, MODS, MOD_DETAIL,
             EDIT_INSTANCE, DOWNLOAD_DIALOG, GAME_LOADING):
    text = path.read_text(encoding="utf-8", errors="replace")
    for old, new in palette.items():
        text = text.replace(old, new)
    # Large UI cards should use the shared glass tokens wherever the old files used a dark opaque canvas.
    text = text.replace("Color.Black.copy(alpha = 0.35f)", "Color(0x667182D7)")
    text = text.replace("Color.Black.copy(alpha = 0.45f)", "Color(0x775D71C8)")
    text = text.replace("Color.Black.copy(alpha = 0.60f)", "Color(0x996071C6)")
    path.write_text(text, encoding="utf-8")

# Update the running app route table. The Home shortcuts in the screenshots now open actual screens,
# rather than falling through to the generic Settings page.
dashboard = DASHBOARD.read_text(encoding="utf-8")
marker = dashboard.find("// NWC STRATA GLOBAL SECTION RAIL")
if marker >= 0:
    row_start = dashboard.find("Row(Modifier.fillMaxSize()) {", marker)
    if row_start < 0:
        raise SystemExit("Could not find the temporary global navigation wrapper.")
    open_brace = dashboard.find("{", row_start)
    row_end = matching_brace(dashboard, open_brace)
    when_start = dashboard.find("when (currentTab)", row_start)
    if when_start < 0 or when_start > row_end:
        raise SystemExit("Could not find the currentTab router inside the temporary wrapper.")
    when_open = dashboard.find("{", when_start)
    when_end = matching_brace(dashboard, when_open)
    when_block = dashboard[when_start:when_end + 1]
    dashboard = dashboard[:marker] + when_block + dashboard[row_end + 1:]
else:
    if "BLVersionsPage(" not in dashboard:
        raise SystemExit("Dashboard already lacks the STRATA wrapper and has no versions route insertion point.")

anchor = 'when (currentTab) {\n                            "mods" -> ModsScreen('
routes = r'''when (currentTab) {
                            "versions" -> BLVersionsPage(
                                instances = instances,
                                selectedId = selectedInstance?.id,
                                onSelect = { inst -> InstanceManager.selectInstance(inst) },
                                onCreate = { currentTab = "create_instance" },
                                onEdit = { inst ->
                                    InstanceManager.selectInstance(inst)
                                    showEditInstanceDialog = true
                                },
                                onPlay = { inst ->
                                    InstanceManager.selectInstance(inst)
                                    startInstance(inst)
                                },
                                onDelete = { inst -> instanceToDelete = inst },
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
                            "fps" -> BLFpsSettingsScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize(),
                                instance = selectedInstance
                            )
                            "stretch" -> BLStretchSettingsScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
                            "features" -> BLFeaturesScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
                            "crosshair" -> BLCrosshairSettingsScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
                            "graphics" -> BLGraphicsSettingsScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
                            "textures" -> BLTexturesScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
                            "mods" -> ModsScreen('''
if anchor in dashboard:
    dashboard = dashboard.replace(anchor, routes, 1)
else:
    if '"versions" -> BLVersionsPage(' not in dashboard:
        raise SystemExit("Could not insert Lumina screen routes into DashboardScreen.")
DASHBOARD.write_text(dashboard, encoding="utf-8")

# The generated scene is the single background source. Disable legacy seasonal overlays so they
# cannot add duplicated or image-like artwork on top of the new background.
dashboard = DASHBOARD.read_text(encoding="utf-8")
dashboard = dashboard.replace("if (launcherSettings.snowEnabled) {", "if (false && launcherSettings.snowEnabled) {")
dashboard = dashboard.replace("if (christmasDecor) {", "if (false && christmasDecor) {")
dashboard, removed_home_layers = replace_kotlin_calls(
    dashboard, "HomeBackground", "NWCGeneratedBackdrop(Modifier.fillMaxSize())"
)
if removed_home_layers == 0:
    raise SystemExit("Expected a legacy HomeBackground call to replace, but none was found.")
DASHBOARD.write_text(dashboard, encoding="utf-8")

# Keep the in-game frame visible behind the overlay and use the exact same LUMINA materials.
menu = JAVA / "BLClientBMenu.kt"
menu_text = menu.read_text(encoding="utf-8")
menu_text = menu_text.replace("Color(0x99080A0B)", "Color(0x7A142B79)")
menu_text = menu_text.replace("Color(0xD9080A0B)", "Color(0x7A142B79)")
menu_text = menu_text.replace("Color(0xB9080A0B)", "Color(0x3D142B79)")
menu.write_text(menu_text, encoding="utf-8")

# Version metadata: the root VERSION drives Gradle's base name; BL_CLIENT_VERSION drives CI checks.
VERSION_FILE.write_text("1.2.05\n", encoding="utf-8")
ROOT_VERSION.write_text("1.2.05\n", encoding="utf-8")
gradle = GRADLE.read_text(encoding="utf-8")
code_matches = list(re.finditer(r"(?m)^(\s*versionCode\s*=\s*)(?:\d[\d_]*)\s*$", gradle))
if len(code_matches) != 1:
    raise SystemExit("Expected exactly one isolated-app versionCode, found " + str(len(code_matches)))
m = code_matches[0]
gradle = gradle[:m.start()] + m.group(1) + "1_002_005" + gradle[m.end():]
name_matches = list(re.finditer(r'(?ms)^(\s*versionName\s*=.*?^\s*\?:\s*")([^"]+)(".*?$)', gradle))
if len(name_matches) != 1:
    raise SystemExit("Expected exactly one versionName fallback, found " + str(len(name_matches)))
m = name_matches[0]
gradle = gradle[:m.start()] + m.group(1) + "1.2.05" + m.group(3) + gradle[m.end():]
if "versionCode = 1_002_005" not in gradle or '?: "1.2.05"' not in gradle:
    raise SystemExit("Gradle version metadata did not update to 1.2.05.")
GRADLE.write_text(gradle, encoding="utf-8")

# Guard against the old wallpaper implementation being reintroduced by this patch.
for path in (DASHBOARD, HOME, SETTINGS):
    content = path.read_text(encoding="utf-8", errors="replace")
    if "HomeBackground(" in content and path == DASHBOARD:
        raise SystemExit("Dashboard still calls the photo/video HomeBackground composable.")
    if "SettingBackgroundRow(onChange = onChangeBackground)" in content:
        raise SystemExit("Settings still exposes the wallpaper picker row.")

for path in (HOME, DESIGN, NAV, VERSIONS, DASHBOARD, FPS, FEATURES, STRETCH, CROSSHAIR,
             GRAPHICS, SETTINGS, ACCOUNTS, MODS, MOD_DETAIL, EDIT_INSTANCE, DOWNLOAD_DIALOG):
    if not path.is_file():
        raise SystemExit("Missing final screen after LUMINA patch: " + str(path))

print("NWC 1.2.05 LUMINA applied.")
print("Home, version registry, all screen routes, FPS, Stretch, Features, Crosshair, Graphics and game menu use the new system.")
print("Accounts, Settings, Mods, profile and download dialogs retain existing callbacks and state logic.")
print("Photo/video backgrounds are disabled; the native Compose backdrop is the only background.")
print("Gradle version metadata: 1.2.05 / 1002005. Restyled source files:", restyled_files)
