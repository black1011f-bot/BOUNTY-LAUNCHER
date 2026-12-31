#!/usr/bin/env python3
"""NWC 1.2.04 STRATA: replace the old launcher shell, section navigation and in-game menu."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
SCREENS = JAVA / "ui/screens"
HOME = SCREENS / "BLHomeScene.kt"
DESIGN = SCREENS / "BLDesignSystem.kt"
NAV = SCREENS / "BLLauncherChrome.kt"
VERSIONS = SCREENS / "BLVersionsScreen.kt"
DASHBOARD = SCREENS / "DashboardScreen.kt"
SETTINGS = SCREENS / "SettingsScreen.kt"
MENU = JAVA / "BLClientBMenu.kt"
VERSION_FILE = ROOT / "BL_CLIENT_VERSION"

for p in (APP, JAVA, SCREENS, HOME, DESIGN, NAV, VERSIONS, DASHBOARD, SETTINGS, MENU, VERSION_FILE):
    if not p.exists():
        raise SystemExit("Required NWC source missing: " + str(p))

def add_import(source, package):
    line = "import " + package
    if line not in source:
        idx = source.find("\n")
        if idx < 0:
            raise SystemExit("Malformed Kotlin source while adding " + line)
        source = source[:idx + 1] + "\n" + line + "\n" + source[idx + 1:]
    return source

def replace_function_body(source, name, body):
    marker = "fun " + name + "("
    start = source.find(marker)
    if start < 0:
        raise SystemExit("Function missing: " + name)
    sig_end = source.find(") {", start)
    if sig_end < 0:
        raise SystemExit("Function signature end missing: " + name)
    opening = sig_end + 2
    i = opening
    depth = 0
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
                return source[:opening] + body + source[i + 1:]
        i += 1
    raise SystemExit("Could not match function body: " + name)

# STRATA uses warm mineral tones and editorial typography; no wallpaper images or video.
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
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private val NWCStrataFont = FontFamily(Font(com.israadev.nuxlauncher.R.font.bl_onest))

object NWCColors {
    val Background = Color(0xFF0D1011)
    val BackgroundDeep = Color(0xFF080B0C)
    val BackgroundSoft = Color(0xFF14191A)
    val Rail = Color(0xFF111516)
    val Surface = Color(0xFF1B2021)
    val SurfaceRaised = Color(0xFF252B2B)
    val SurfaceActive = Color(0xFF3B2A23)
    val Border = Color(0xFF3A4140)
    val BorderStrong = Color(0xFF6B5144)
    val Accent = Color(0xFFF0784F)
    val AccentSoft = Color(0xFFFFC5A8)
    val AccentSecondary = Color(0xFF91C8B2)
    val AccentSecondary = Color(0xFF91C8B2)
    val AccentDark = Color(0xFF23140F)
    val Text = Color(0xFFF0E9DF)
    val Muted = Color(0xFFB2A89C)
    val Danger = Color(0xFFF06B63)
    val Success = Color(0xFF91C8B2)
    val Track = Color(0xFF414947)
}

/** A geometric backdrop drawn at runtime. It does not load or bundle any photo or video. */
@Composable
fun NWCGeneratedBackdrop(modifier: Modifier = Modifier) {
    Canvas(modifier = modifier.fillMaxSize()) {
        val w = size.width
        val h = size.height
        drawRect(
            Brush.linearGradient(
                listOf(Color(0xFF0B0E0F), Color(0xFF151B1B), Color(0xFF0D1011)),
                start = Offset(0f, 0f),
                end = Offset(w, h)
            )
        )
        val glow = minOf(w, h) * 0.62f
        drawCircle(
            Brush.radialGradient(
                listOf(Color(0x35F0784F), Color(0x12F0784F), Color.Transparent),
                center = Offset(w * 0.91f, h * 0.08f),
                radius = glow
            ),
            center = Offset(w * 0.91f, h * 0.08f),
            radius = glow
        )
        drawCircle(
            Brush.radialGradient(
                listOf(Color(0x2291C8B2), Color(0x0B91C8B2), Color.Transparent),
                center = Offset(w * 0.10f, h * 0.90f),
                radius = glow * 0.84f
            ),
            center = Offset(w * 0.10f, h * 0.90f),
            radius = glow * 0.84f
        )
        val line = Color(0x1BDFD0BD)
        val step = 54.dp.toPx()
        var x = -h
        while (x < w + h) {
            drawLine(line, Offset(x, 0f), Offset(x + h * 0.72f, h), strokeWidth = 0.7.dp.toPx())
            x += step
        }
        drawLine(Color(0x44F0784F), Offset(w * 0.72f, 0f), Offset(w, h * 0.21f), strokeWidth = 1.3.dp.toPx())
        drawLine(Color(0x3391C8B2), Offset(0f, h * 0.82f), Offset(w * 0.23f, h), strokeWidth = 1.dp.toPx())
        drawCircle(Color(0x22F0E9DF), radius = 2.2.dp.toPx(), center = Offset(w * 0.79f, h * 0.78f))
        drawCircle(Color(0x2291C8B2), radius = 1.5.dp.toPx(), center = Offset(w * 0.84f, h * 0.83f))
    }
}

/** Structural panel material: no glass blur, no old rounded-card gradient. */
fun Modifier.blLiquidGlass(shape: Shape, selected: Boolean = false): Modifier {
    val fill = if (selected) NWCColors.SurfaceActive else NWCColors.Surface
    val edge = if (selected) NWCColors.Accent.copy(alpha = 0.88f) else NWCColors.Border
    return shadow(if (selected) 8.dp else 2.dp, shape, clip = false)
        .clip(shape)
        .background(fill, shape)
        .border(if (selected) 1.4.dp else 1.dp, edge, shape)
}
fun Modifier.blHomeGlass(shape: Shape, selected: Boolean = false): Modifier = blLiquidGlass(shape, selected)

@Composable
fun BLBrandFont(content: @Composable () -> Unit) {
    CompositionLocalProvider(
        LocalTextStyle provides LocalTextStyle.current.copy(fontFamily = NWCStrataFont)
    ) { content() }
}

/** Page heading is editorial: a small index, a large title and a short rule. */
@Composable
fun BLSectionHeader(
    title: String,
    subtitle: String,
    modifier: Modifier = Modifier,
    actionLabel: String? = null,
    onAction: (() -> Unit)? = null
) {
    Column(modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(5.dp)) {
        Text("NWC   /   WORKSPACE", color = NWCColors.Accent, fontSize = 8.sp,
            fontWeight = FontWeight.Black, letterSpacing = 1.8.sp)
        Text(title, color = NWCColors.Text, fontSize = 25.sp, lineHeight = 29.sp,
            fontWeight = FontWeight.Black, maxLines = 2)
        Text(subtitle, color = NWCColors.Muted, fontSize = 10.sp, lineHeight = 15.sp, maxLines = 3)
        Box(Modifier.fillMaxWidth().padding(top = 5.dp).height(1.dp).background(NWCColors.Border))
        if (actionLabel != null && onAction != null) {
            OutlinedButton(
                onClick = onAction,
                modifier = Modifier.fillMaxWidth().heightIn(min = 44.dp),
                shape = RoundedCornerShape(7.dp),
                border = androidx.compose.foundation.BorderStroke(1.dp, NWCColors.BorderStrong),
                colors = ButtonDefaults.outlinedButtonColors(
                    containerColor = NWCColors.SurfaceRaised,
                    contentColor = NWCColors.AccentSoft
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
            fontWeight = FontWeight.Black, letterSpacing = 1.15.sp)
        if (!subtitle.isNullOrBlank()) {
            Text(subtitle, color = NWCColors.Muted, fontSize = 9.sp, lineHeight = 13.sp)
        }
    }
}
'''

HOME_SOURCE = r'''package com.israadev.nuxlauncher.ui.screens

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.focusable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.*
import androidx.compose.material3.Icon
import androidx.compose.material3.Surface
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.core.models.Instance
import com.israadev.nuxlauncher.core.models.UserAccount

@Composable
fun BLHomeScene(
    instance: Instance?,
    instances: List<Instance>,
    selectedInstanceId: String?,
    onSelectInstance: (Instance) -> Unit,
    isReady: Boolean,
    account: UserAccount?,
    showSkin: Boolean,
    skinScale: Float,
    rendererLabel: String,
    onOpenAbout: () -> Unit,
    onOpenHelp: () -> Unit,
    onPickInstance: () -> Unit,
    onPlay: () -> Unit,
    onRestoreGame: () -> Unit,
    onCreateInstance: () -> Unit,
    onEditInstance: () -> Unit,
    onNavigate: (String) -> Unit,
    startInset: Dp,
    endInset: Dp,
    modifier: Modifier = Modifier
) {
    @Suppress("UNUSED_VARIABLE")
    val preserved = listOf(showSkin, skinScale, rendererLabel, account, onOpenHelp, onOpenAbout)
    val installed = remember(instances) {
        instances.filter { it.isDownloaded }.sortedByDescending { it.createdTime }
    }
    val legacy = instance?.loader?.let {
        it.contains("rust", true) || it.contains("starling", true) || it.contains("horizon", true)
    } ?: false

    BoxWithConstraints(modifier.fillMaxSize()) {
        val compact = maxWidth < 820.dp
        NWCGeneratedBackdrop(Modifier.fillMaxSize())
        Row(Modifier.fillMaxSize().padding(top = 10.dp, bottom = 10.dp)) {
            BLLauncherSidebar(
                currentTab = "home",
                width = if (compact) 64.dp else 78.dp,
                modifier = Modifier.fillMaxHeight(),
                onNavigate = onNavigate
            )
            Spacer(Modifier.width(if (compact) 10.dp else 18.dp))
            Column(
                Modifier.weight(1f).fillMaxHeight()
                    .padding(end = 14.dp + endInset, start = startInset, top = 7.dp, bottom = 4.dp)
            ) {
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    Image(
                        painterResource(com.israadev.nuxlauncher.R.drawable.bl_client_icon),
                        contentDescription = "NWC",
                        contentScale = ContentScale.Crop,
                        modifier = Modifier.size(36.dp).clip(RoundedCornerShape(8.dp))
                    )
                    Spacer(Modifier.width(10.dp))
                    Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(1.dp)) {
                        Text("NEW WORLD CRAFT", color = NWCColors.Text, fontSize = 13.sp,
                            fontWeight = FontWeight.Black, letterSpacing = 1.1.sp)
                        Text("LAUNCH CONTROL  /  ANDROID", color = NWCColors.Muted, fontSize = 8.sp,
                            fontWeight = FontWeight.Bold, letterSpacing = 1.35.sp)
                    }
                    NWCAccountStamp(account != null) { onNavigate("accounts") }
                    Spacer(Modifier.width(8.dp))
                    NWCHeaderAction("?", "Справка", onOpenHelp)
                    Spacer(Modifier.width(6.dp))
                    NWCHeaderAction("i", "О клиенте", onOpenAbout)
                }
                Spacer(Modifier.height(15.dp))
                if (compact) {
                    Column(
                        Modifier.weight(1f).fillMaxWidth().verticalScroll(rememberScrollState()),
                        verticalArrangement = Arrangement.spacedBy(13.dp)
                    ) {
                        NWCLaunchStage(instance, legacy, isReady, onPickInstance, onPlay,
                            onCreateInstance, onRestoreGame, onEditInstance)
                        NWCBuildLedger(installed, selectedInstanceId, onSelectInstance, onPickInstance)
                    }
                } else {
                    Row(Modifier.weight(1f).fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(18.dp)) {
                        Column(Modifier.weight(1.55f).fillMaxHeight(),
                            verticalArrangement = Arrangement.spacedBy(13.dp)) {
                            NWCLaunchStage(instance, legacy, isReady, onPickInstance, onPlay,
                                onCreateInstance, onRestoreGame, onEditInstance)
                            Spacer(Modifier.weight(1f))
                            Row(Modifier.fillMaxWidth().heightIn(min = 48.dp),
                                verticalAlignment = Alignment.CenterVertically) {
                                Text("СТАТУС СИСТЕМЫ", color = NWCColors.Muted, fontSize = 8.sp,
                                    fontWeight = FontWeight.Black, letterSpacing = 1.25.sp)
                                Spacer(Modifier.weight(1f))
                                Text(if (isReady && !legacy) "READY" else "CHECK REQUIRED",
                                    color = if (isReady && !legacy) NWCColors.Success else NWCColors.Accent,
                                    fontSize = 9.sp, fontWeight = FontWeight.Black, letterSpacing = 1.sp)
                            }
                        }
                        NWCBuildLedger(installed, selectedInstanceId, onSelectInstance, onPickInstance,
                            Modifier.widthIn(min = 210.dp, max = 286.dp).fillMaxHeight())
                    }
                }
                Spacer(Modifier.height(5.dp))
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    Text("NWC  /  STRATA INTERFACE", color = NWCColors.Muted.copy(alpha = 0.65f),
                        fontSize = 7.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.3.sp)
                    Spacer(Modifier.weight(1f))
                    Text("ARM64   •   MINECRAFT JAVA", color = NWCColors.Muted.copy(alpha = 0.65f),
                        fontSize = 7.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.sp)
                }
            }
        }
    }
}

@Composable
private fun NWCLaunchStage(
    instance: Instance?,
    legacy: Boolean,
    ready: Boolean,
    onPick: () -> Unit,
    onLaunch: () -> Unit,
    onCreate: () -> Unit,
    onRestore: () -> Unit,
    onEdit: () -> Unit
) {
    Column(
        Modifier.fillMaxWidth().heightIn(min = 230.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        Text("01  /  ACTIVE ENVIRONMENT", color = NWCColors.Accent, fontSize = 8.sp,
            fontWeight = FontWeight.Black, letterSpacing = 1.7.sp)
        Text("ГОТОВЬСЯ\nК ЗАПУСКУ", color = NWCColors.Text, fontSize = 29.sp,
            lineHeight = 31.sp, fontWeight = FontWeight.Black, letterSpacing = (-0.5).sp)
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.Bottom) {
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("ТЕКУЩАЯ СБОРКА", color = NWCColors.Muted, fontSize = 8.sp,
                    fontWeight = FontWeight.Bold, letterSpacing = 1.2.sp)
                Text(instance?.name ?: "Сборка не выбрана", color = NWCColors.Text, fontSize = 16.sp,
                    fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                Text(
                    if (instance != null) "Minecraft " + instance.mcVersion + "   /   " + instance.loader.uppercase()
                    else "Открой библиотеку и выбери окружение",
                    color = NWCColors.Muted, fontSize = 9.sp, maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
            }
            NWCStateMark(
                if (instance == null) "EMPTY" else if (ready && !legacy) "READY" else "PENDING",
                ready && !legacy
            )
        }
        Box(Modifier.fillMaxWidth().height(1.dp).background(NWCColors.Border))
        NWCLaunchButton(
            title = if (instance == null) "ВЫБРАТЬ СБОРКУ" else "ЗАПУСТИТЬ",
            hint = if (instance == null) "Сначала укажи версию Minecraft" else "Начать игровую сессию",
            enabled = instance == null || (!legacy && ready),
            onClick = { if (instance == null) onPick() else onLaunch() }
        )
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            NWCUtilityAction("Новая сборка", "Создать профиль", "＋", Modifier.weight(1f), onCreate)
            NWCUtilityAction("Проверить файлы", "Восстановление", "↻", Modifier.weight(1f), onRestore)
            NWCUtilityAction("Параметры", "Изменить профиль", "⌘", Modifier.weight(1f), onEdit)
        }
        if (legacy) {
            Text("Эта сборка использует загрузчик, который сейчас не поддерживается клиентом. Выбери совместимый профиль.",
                color = NWCColors.AccentSoft, fontSize = 9.sp, lineHeight = 14.sp)
        }
    }
}

@Composable
private fun NWCBuildLedger(
    installed: List<Instance>,
    selectedId: String?,
    onSelect: (Instance) -> Unit,
    onOpenLibrary: () -> Unit,
    modifier: Modifier = Modifier
) {
    Column(
        modifier.fillMaxWidth().background(NWCColors.Rail, RoundedCornerShape(8.dp))
            .border(1.dp, NWCColors.Border, RoundedCornerShape(8.dp))
            .padding(horizontal = 12.dp, vertical = 13.dp),
        verticalArrangement = Arrangement.spacedBy(9.dp)
    ) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text("02  /  LIBRARY", color = NWCColors.Accent, fontSize = 8.sp,
                    fontWeight = FontWeight.Black, letterSpacing = 1.4.sp)
                Text("Сборки", color = NWCColors.Text, fontSize = 16.sp, fontWeight = FontWeight.Black)
            }
            Text(installed.size.toString().padStart(2, '0'), color = NWCColors.AccentSoft,
                fontSize = 19.sp, fontWeight = FontWeight.Black)
        }
        Box(Modifier.fillMaxWidth().height(1.dp).background(NWCColors.Border))
        if (installed.isEmpty()) {
            Column(Modifier.fillMaxWidth().padding(vertical = 14.dp), verticalArrangement = Arrangement.spacedBy(5.dp)) {
                Text("БИБЛИОТЕКА ПУСТА", color = NWCColors.Text, fontSize = 9.sp, fontWeight = FontWeight.Bold)
                Text("Установленные версии появятся здесь.", color = NWCColors.Muted, fontSize = 8.sp, lineHeight = 12.sp)
            }
        } else {
            Column(Modifier.weight(1f, fill = false).verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(1.dp)) {
                installed.take(12).forEachIndexed { index, item ->
                    val selected = item.id == selectedId
                    Row(
                        Modifier.fillMaxWidth().clip(RoundedCornerShape(4.dp))
                            .background(if (selected) NWCColors.SurfaceActive else Color.Transparent)
                            .clickable { onSelect(item) }.focusable()
                            .padding(horizontal = 7.dp, vertical = 9.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text((index + 1).toString().padStart(2, '0'), color = NWCColors.Muted,
                            fontSize = 8.sp, fontWeight = FontWeight.Bold)
                        Spacer(Modifier.width(9.dp))
                        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                            Text(item.name, color = NWCColors.Text, fontSize = 9.sp,
                                fontWeight = if (selected) FontWeight.Black else FontWeight.Medium,
                                maxLines = 1, overflow = TextOverflow.Ellipsis)
                            Text(item.mcVersion + "  /  " + item.loader.uppercase(),
                                color = NWCColors.Muted, fontSize = 7.sp, maxLines = 1)
                        }
                        if (selected) Text("●", color = NWCColors.Accent, fontSize = 8.sp)
                    }
                    Box(Modifier.fillMaxWidth().height(1.dp).background(NWCColors.Border.copy(alpha = 0.55f)))
                }
            }
        }
        NWCUtilityAction("Открыть библиотеку", "Все версии и фильтры", "↗",
            Modifier.fillMaxWidth(), onOpenLibrary)
    }
}

@Composable
private fun NWCLaunchButton(title: String, hint: String, enabled: Boolean, onClick: () -> Unit) {
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val scale = animateFloatAsState(if (pressed && enabled) 0.985f else 1f,
        animationSpec = tween(110), label = "strata-launch-press").value
    Row(
        Modifier.fillMaxWidth().scale(scale).clip(RoundedCornerShape(7.dp))
            .background(if (enabled) NWCColors.Accent else NWCColors.SurfaceRaised)
            .clickable(interactionSource = interaction, indication = null, enabled = enabled, onClick = onClick)
            .padding(horizontal = 16.dp, vertical = 13.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
            Text(title, color = if (enabled) NWCColors.AccentDark else NWCColors.Muted,
                fontSize = 13.sp, fontWeight = FontWeight.Black, letterSpacing = 1.2.sp)
            Text(hint, color = if (enabled) NWCColors.AccentDark.copy(alpha = 0.74f) else NWCColors.Muted,
                fontSize = 8.sp, fontWeight = FontWeight.Medium)
        }
        Text("↗", color = if (enabled) NWCColors.AccentDark else NWCColors.Muted,
            fontSize = 22.sp, fontWeight = FontWeight.Black)
    }
}

@Composable
private fun NWCUtilityAction(title: String, hint: String, glyph: String,
    modifier: Modifier = Modifier, onClick: () -> Unit) {
    Column(
        modifier.heightIn(min = 55.dp).clip(RoundedCornerShape(6.dp))
            .background(NWCColors.Surface)
            .border(1.dp, NWCColors.Border, RoundedCornerShape(6.dp))
            .clickable(onClick = onClick).focusable()
            .padding(horizontal = 8.dp, vertical = 8.dp),
        verticalArrangement = Arrangement.spacedBy(4.dp)
    ) {
        Text(glyph, color = NWCColors.Accent, fontSize = 16.sp, fontWeight = FontWeight.Black)
        Text(title, color = NWCColors.Text, fontSize = 8.sp, fontWeight = FontWeight.Bold, maxLines = 1,
            overflow = TextOverflow.Ellipsis)
        Text(hint, color = NWCColors.Muted, fontSize = 7.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

@Composable
private fun NWCStateMark(label: String, ready: Boolean) {
    Column(horizontalAlignment = Alignment.End, verticalArrangement = Arrangement.spacedBy(3.dp)) {
        Text(label, color = if (ready) NWCColors.Success else NWCColors.Accent,
            fontSize = 8.sp, fontWeight = FontWeight.Black, letterSpacing = 1.1.sp)
        Box(Modifier.width(48.dp).height(2.dp).background(if (ready) NWCColors.Success else NWCColors.Border))
    }
}

@Composable
private fun NWCAccountStamp(hasAccount: Boolean, onClick: () -> Unit) {
    Row(Modifier.clip(RoundedCornerShape(5.dp)).background(NWCColors.Surface)
        .border(1.dp, NWCColors.Border, RoundedCornerShape(5.dp))
        .clickable(onClick = onClick).padding(horizontal = 8.dp, vertical = 7.dp),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        Box(Modifier.size(6.dp).clip(RoundedCornerShape(50)).background(if (hasAccount) NWCColors.Success else NWCColors.Muted))
        Text(if (hasAccount) "ПРОФИЛЬ ПОДКЛЮЧЁН" else "ВОЙТИ", color = NWCColors.Text,
            fontSize = 7.sp, fontWeight = FontWeight.Bold)
    }
}

@Composable
private fun NWCHeaderAction(label: String, description: String, onClick: () -> Unit) {
    Surface(Modifier.size(30.dp).clip(RoundedCornerShape(5.dp)).clickable(onClick = onClick),
        color = NWCColors.Surface, shape = RoundedCornerShape(5.dp),
        border = androidx.compose.foundation.BorderStroke(1.dp, NWCColors.Border)) {
        Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
            Text(label, color = NWCColors.AccentSoft, fontSize = 12.sp, fontWeight = FontWeight.Black)
        }
    }
}
'''

NAV_SOURCE = r'''package com.israadev.nuxlauncher.ui.screens

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.*
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.Icon
import androidx.compose.material3.Surface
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
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private data class NWCNavEntry(val label: String, val route: String, val icon: ImageVector)

private val NWCNavEntries = listOf(
    NWCNavEntry("Обзор", "home", Icons.Outlined.Dashboard),
    NWCNavEntry("Сборки", "versions", Icons.Outlined.ViewInAr),
    NWCNavEntry("Ввод", "gui_editor", Icons.Outlined.Gamepad),
    NWCNavEntry("Быстродействие", "fps", Icons.Outlined.Speed),
    NWCNavEntry("Модули", "mods", Icons.Outlined.Extension),
    NWCNavEntry("Экран", "stretch", Icons.Outlined.AspectRatio),
    NWCNavEntry("Инструменты", "features", Icons.Outlined.Build),
    NWCNavEntry("Прицел", "crosshair", Icons.Outlined.CenterFocusStrong),
    NWCNavEntry("Профиль", "accounts", Icons.Outlined.Person),
    NWCNavEntry("Система", "settings", Icons.Outlined.Tune)
)

fun blLauncherSidebarWidth(screenWidthDp: Int): Dp = if (screenWidthDp < 700) 64.dp else 78.dp

@Composable
fun BLLauncherSidebar(
    currentTab: String,
    width: Dp,
    modifier: Modifier = Modifier,
    onNavigate: (String) -> Unit
) {
    Column(
        modifier.width(width).background(NWCColors.Rail).padding(horizontal = 6.dp, vertical = 8.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(4.dp)
    ) {
        Text("NWC", color = NWCColors.Accent, fontSize = 15.sp, fontWeight = FontWeight.Black,
            letterSpacing = 1.2.sp, modifier = Modifier.padding(vertical = 9.dp))
        Box(Modifier.fillMaxWidth().height(1.dp).background(NWCColors.Border))
        Column(Modifier.weight(1f).fillMaxWidth().verticalScroll(rememberScrollState()),
            horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(3.dp)) {
            NWCNavEntries.forEach { item ->
                NWCNavRailItem(item, currentTab == item.route) { onNavigate(item.route) }
            }
        }
        Text("1.2.04", color = NWCColors.Muted, fontSize = 7.sp, fontWeight = FontWeight.Bold,
            modifier = Modifier.padding(vertical = 7.dp))
    }
}

@Composable
private fun NWCNavRailItem(item: NWCNavEntry, selected: Boolean, onClick: () -> Unit) {
    val shape = RoundedCornerShape(6.dp)
    Column(
        Modifier.fillMaxWidth().heightIn(min = 49.dp).clip(shape)
            .background(if (selected) NWCColors.SurfaceActive else Color.Transparent)
            .border(if (selected) 1.dp else 0.dp,
                if (selected) NWCColors.BorderStrong else Color.Transparent, shape)
            .clickable(onClick = onClick).padding(vertical = 6.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(3.dp)
    ) {
        Icon(item.icon, contentDescription = item.label,
            tint = if (selected) NWCColors.Accent else NWCColors.Muted, modifier = Modifier.size(18.dp))
        Text(item.label, color = if (selected) NWCColors.Text else NWCColors.Muted,
            fontSize = 6.5.sp, fontWeight = if (selected) FontWeight.Black else FontWeight.Medium,
            maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

@Composable
fun BLNavigationMenu(
    currentTab: String,
    modifier: Modifier = Modifier,
    onNavigate: (String) -> Unit,
    onOpenAbout: (() -> Unit)? = null
) {
    var expanded by rememberSaveable { mutableStateOf(false) }
    Box(modifier) {
        Surface(
            Modifier.size(34.dp).clip(RoundedCornerShape(5.dp)).clickable { expanded = true },
            shape = RoundedCornerShape(5.dp), color = NWCColors.Surface,
            border = androidx.compose.foundation.BorderStroke(1.dp, NWCColors.Border)
        ) {
            Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                Icon(Icons.Outlined.MoreHoriz, contentDescription = "Дополнительные команды",
                    tint = NWCColors.AccentSoft, modifier = Modifier.size(19.dp))
            }
        }
        DropdownMenu(expanded = expanded, onDismissRequest = { expanded = false },
            modifier = Modifier.background(NWCColors.Rail)) {
            NWCNavEntries.forEach { item ->
                DropdownMenuItem(
                    text = { Text(item.label, color = NWCColors.Text, fontSize = 11.sp) },
                    leadingIcon = { Icon(item.icon, null, tint = if (currentTab == item.route) NWCColors.Accent else NWCColors.Muted) },
                    onClick = { expanded = false; onNavigate(item.route) }
                )
            }
            if (onOpenAbout != null) {
                DropdownMenuItem(
                    text = { Text("Сведения о клиенте", color = NWCColors.Text, fontSize = 11.sp) },
                    leadingIcon = { Icon(Icons.Outlined.Info, null, tint = NWCColors.Muted) },
                    onClick = { expanded = false; onOpenAbout() }
                )
            }
        }
    }
}
'''

VERSIONS_SOURCE = r'''package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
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
import androidx.compose.material.icons.outlined.DeleteOutline
import androidx.compose.material.icons.outlined.Download
import androidx.compose.material.icons.outlined.Edit
import androidx.compose.material.icons.outlined.PlayArrow
import androidx.compose.material.icons.outlined.Search
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.OutlinedButton
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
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
    var query by remember { mutableStateOf("") }
    var filter by remember { mutableStateOf("ВСЕ") }
    val filtered = remember(instances, query, filter) {
        instances.filter { item ->
            val matchesQuery = query.isBlank() || item.name.contains(query, true) ||
                item.mcVersion.contains(query, true) || item.loader.contains(query, true)
            val matchesFilter = when (filter) {
                "УСТАНОВЛЕНЫ" -> item.isDownloaded
                "ОЖИДАЮТ" -> !item.isDownloaded
                else -> true
            }
            matchesQuery && matchesFilter
        }.sortedWith(compareByDescending<Instance> { it.isDownloaded }.thenBy { it.name.lowercase() })
    }
    val selected = filtered.firstOrNull { it.id == selectedId } ?: filtered.firstOrNull()

    BoxWithConstraints(modifier.fillMaxSize()) {
        val compact = maxWidth < 760.dp
        NWCGeneratedBackdrop(Modifier.fillMaxSize())
        Column(Modifier.fillMaxSize().padding(horizontal = 16.dp, vertical = 12.dp),
            verticalArrangement = Arrangement.spacedBy(11.dp)) {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                OutlinedButton(onClick = onNavigateBack, contentPadding = PaddingValues(horizontal = 9.dp, vertical = 5.dp),
                    border = androidx.compose.foundation.BorderStroke(1.dp, NWCColors.Border), shape = RoundedCornerShape(5.dp)) {
                    Icon(Icons.Outlined.ArrowBack, null, tint = NWCColors.AccentSoft, modifier = Modifier.size(15.dp))
                }
                Spacer(Modifier.width(12.dp))
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Text("NWC  /  BUILD REGISTRY", color = NWCColors.Accent, fontSize = 8.sp,
                        fontWeight = FontWeight.Black, letterSpacing = 1.5.sp)
                    Text("Библиотека сборок", color = NWCColors.Text, fontSize = 23.sp,
                        fontWeight = FontWeight.Black)
                }
                Button(onClick = onCreate, shape = RoundedCornerShape(5.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = NWCColors.Accent, contentColor = NWCColors.AccentDark),
                    contentPadding = PaddingValues(horizontal = 13.dp, vertical = 8.dp)) {
                    Icon(Icons.Outlined.Add, null, modifier = Modifier.size(15.dp))
                    Spacer(Modifier.width(5.dp))
                    Text("СОЗДАТЬ", fontSize = 9.sp, fontWeight = FontWeight.Black)
                }
            }
            Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(5.dp)).background(NWCColors.Surface)
                .border(1.dp, NWCColors.Border, RoundedCornerShape(5.dp)).padding(horizontal = 11.dp, vertical = 9.dp),
                verticalAlignment = Alignment.CenterVertically) {
                Icon(Icons.Outlined.Search, null, tint = NWCColors.Muted, modifier = Modifier.size(16.dp))
                Spacer(Modifier.width(8.dp))
                Box(Modifier.weight(1f)) {
                    if (query.isBlank()) Text("Название, версия или загрузчик", color = NWCColors.Muted, fontSize = 10.sp)
                    BasicTextField(query, { query = it }, singleLine = true,
                        textStyle = TextStyle(color = NWCColors.Text, fontSize = 10.sp),
                        cursorBrush = androidx.compose.ui.graphics.SolidColor(NWCColors.Accent),
                        modifier = Modifier.fillMaxWidth())
                }
                Text(filtered.size.toString() + " / " + instances.size, color = NWCColors.AccentSoft,
                    fontSize = 8.sp, fontWeight = FontWeight.Bold)
            }
            Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                listOf("ВСЕ", "УСТАНОВЛЕНЫ", "ОЖИДАЮТ").forEach { value ->
                    val active = filter == value
                    Box(Modifier.clip(RoundedCornerShape(4.dp))
                        .background(if (active) NWCColors.Accent else NWCColors.Surface)
                        .border(1.dp, if (active) NWCColors.Accent else NWCColors.Border, RoundedCornerShape(4.dp))
                        .clickable { filter = value }.padding(horizontal = 12.dp, vertical = 7.dp)) {
                        Text(value, color = if (active) NWCColors.AccentDark else NWCColors.Muted,
                            fontSize = 8.sp, fontWeight = FontWeight.Black, letterSpacing = 0.7.sp)
                    }
                }
            }
            if (compact) {
                Column(Modifier.weight(1f).fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                    VersionRegistryList(filtered, selected?.id, onSelect, Modifier.weight(1f))
                    VersionRegistryDetails(selected, onEdit, onPlay, onDelete)
                }
            } else {
                Row(Modifier.weight(1f).fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(13.dp)) {
                    VersionRegistryList(filtered, selected?.id, onSelect, Modifier.width(300.dp).fillMaxHeight())
                    VersionRegistryDetails(selected, onEdit, onPlay, onDelete, Modifier.weight(1f))
                }
            }
        }
    }
}

@Composable
private fun VersionRegistryList(
    items: List<Instance>,
    selectedId: String?,
    onSelect: (Instance) -> Unit,
    modifier: Modifier = Modifier
) {
    Column(modifier.background(NWCColors.Rail, RoundedCornerShape(6.dp))
        .border(1.dp, NWCColors.Border, RoundedCornerShape(6.dp))
        .padding(9.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text("ЭКЗЕМПЛЯРЫ  /  " + items.size, color = NWCColors.AccentSoft,
            fontSize = 8.sp, fontWeight = FontWeight.Black, letterSpacing = 1.sp)
        if (items.isEmpty()) {
            Text("Ничего не найдено. Измени фильтр или создай новую сборку.",
                color = NWCColors.Muted, fontSize = 9.sp, lineHeight = 14.sp)
        } else {
            LazyColumn(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                items(items, key = { it.id }) { instance ->
                    val selected = instance.id == selectedId
                    Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(4.dp))
                        .background(if (selected) NWCColors.SurfaceActive else Color.Transparent)
                        .clickable { onSelect(instance) }.padding(horizontal = 8.dp, vertical = 10.dp),
                        verticalAlignment = Alignment.CenterVertically) {
                        Box(Modifier.width(3.dp).height(28.dp)
                            .background(if (selected) NWCColors.Accent else NWCColors.Border))
                        Spacer(Modifier.width(8.dp))
                        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                            Text(instance.name, color = NWCColors.Text, fontSize = 10.sp,
                                fontWeight = if (selected) FontWeight.Black else FontWeight.Medium,
                                maxLines = 1, overflow = TextOverflow.Ellipsis)
                            Text(instance.mcVersion + "   /   " + instance.loader.uppercase(),
                                color = NWCColors.Muted, fontSize = 7.sp, maxLines = 1)
                        }
                        Text(if (instance.isDownloaded) "OK" else "↓",
                            color = if (instance.isDownloaded) NWCColors.Success else NWCColors.Accent,
                            fontSize = 9.sp, fontWeight = FontWeight.Black)
                    }
                }
            }
        }
    }
}

@Composable
private fun VersionRegistryDetails(
    instance: Instance?,
    onEdit: (Instance) -> Unit,
    onPlay: (Instance) -> Unit,
    onDelete: (Instance) -> Unit,
    modifier: Modifier = Modifier
) {
    Column(modifier.fillMaxWidth().background(NWCColors.Surface, RoundedCornerShape(6.dp))
        .border(1.dp, NWCColors.Border, RoundedCornerShape(6.dp)).padding(15.dp),
        verticalArrangement = Arrangement.spacedBy(9.dp)) {
        if (instance == null) {
            Text("ПРОФИЛЬ НЕ ВЫБРАН", color = NWCColors.Accent, fontSize = 8.sp, fontWeight = FontWeight.Black)
            Text("Выбери сборку слева или создай новую.", color = NWCColors.Muted, fontSize = 10.sp)
        } else {
            Text("SELECTED ENVIRONMENT", color = NWCColors.Accent, fontSize = 8.sp,
                fontWeight = FontWeight.Black, letterSpacing = 1.5.sp)
            Text(instance.mcVersion, color = NWCColors.Text, fontSize = 30.sp,
                fontWeight = FontWeight.Black, letterSpacing = (-0.6).sp)
            Text(instance.name, color = NWCColors.Text, fontSize = 13.sp, fontWeight = FontWeight.Bold)
            Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                VersionMetaTag(instance.loader.uppercase())
                VersionMetaTag(if (instance.isDownloaded) "УСТАНОВЛЕНА" else "НЕ УСТАНОВЛЕНА")
            }
            Box(Modifier.fillMaxWidth().height(1.dp).background(NWCColors.Border))
            Text(if (instance.isDownloaded) "Эта сборка готова к запуску." else
                "Файлы игры ещё не установлены. Запусти установку, чтобы подготовить профиль.",
                color = NWCColors.Muted, fontSize = 9.sp, lineHeight = 14.sp)
            Spacer(Modifier.weight(1f, fill = false))
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                Button(onClick = { onPlay(instance) }, modifier = Modifier.weight(1f),
                    shape = RoundedCornerShape(5.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = NWCColors.Accent, contentColor = NWCColors.AccentDark)) {
                    Icon(if (instance.isDownloaded) Icons.Outlined.PlayArrow else Icons.Outlined.Download,
                        null, modifier = Modifier.size(15.dp))
                    Spacer(Modifier.width(5.dp))
                    Text(if (instance.isDownloaded) "ЗАПУСТИТЬ" else "УСТАНОВИТЬ",
                        fontSize = 8.sp, fontWeight = FontWeight.Black)
                }
                OutlinedButton(onClick = { onEdit(instance) },
                    shape = RoundedCornerShape(5.dp), border = androidx.compose.foundation.BorderStroke(1.dp, NWCColors.BorderStrong)) {
                    Icon(Icons.Outlined.Edit, null, tint = NWCColors.AccentSoft, modifier = Modifier.size(14.dp))
                }
                OutlinedButton(onClick = { onDelete(instance) },
                    shape = RoundedCornerShape(5.dp), border = androidx.compose.foundation.BorderStroke(1.dp, NWCColors.Danger)) {
                    Icon(Icons.Outlined.DeleteOutline, null, tint = NWCColors.Danger, modifier = Modifier.size(14.dp))
                }
            }
        }
    }
}

@Composable
private fun VersionMetaTag(label: String) {
    Box(Modifier.clip(RoundedCornerShape(3.dp)).background(NWCColors.SurfaceRaised)
        .padding(horizontal = 8.dp, vertical = 5.dp)) {
        Text(label, color = NWCColors.AccentSoft, fontSize = 7.sp, fontWeight = FontWeight.Black)
    }
}
'''

# Translate every old color token in the already-generated screens into STRATA before writing the new files.
palette = {
    "0xFF080D18": "0xFF0D1011", "0xFF050A14": "0xFF0B0E0F",
    "0xFF111B2B": "0xFF1B2021", "0xFF1A2940": "0xFF252B2B",
    "0xFF18364A": "0xFF3B2A23", "0xFF2A415E": "0xFF3A4140",
    "0xFF49617E": "0xFF6B5144", "0xFF61E6FF": "0xFFF0784F",
    "0xFFD5F9FF": "0xFFFFC5A8", "0xFFA694FF": "0xFF91C8B2",
    "0xFF071923": "0xFF23140F", "0xFFF5F8FF": "0xFFF0E9DF",
    "0xFF9DAFC8": "0xFFB2A89C", "0xFFFF7089": "0xFFF06B63",
    "0xFF44DDB5": "0xFF91C8B2", "0xFF0B0E13": "0xFF0D1011",
    "0xFF171D26": "0xFF1B2021", "0xFF202936": "0xFF252B2B",
    "0xFF293520": "0xFF3B2A23", "0xFF344152": "0xFF3A4140",
    "0xFFD8F36A": "0xFFF0784F", "0xFFE7F8A8": "0xFFFFC5A8",
    "0xFF151C0A": "0xFF23140F", "0xFF536273": "0xFF6B5144",
    "0xFF9DA9B7": "0xFFB2A89C", "0xFFBDEB82": "0xFF91C8B2",
    "0xFF78B8DE": "0xFF91C8B2"
}
pattern = re.compile("|".join(re.escape(k) for k in sorted(palette, key=len, reverse=True)))
restyled = 0
for path in JAVA.rglob("*.kt"):
    old = path.read_text(encoding="utf-8", errors="replace")
    new = pattern.sub(lambda m: palette[m.group(0)], old)
    if new != old:
        path.write_text(new, encoding="utf-8")
        restyled += 1

DESIGN.write_text(DESIGN_SOURCE, encoding="utf-8")
HOME.write_text(HOME_SOURCE, encoding="utf-8")
NAV.write_text(NAV_SOURCE, encoding="utf-8")
VERSIONS.write_text(VERSIONS_SOURCE, encoding="utf-8")

# A single new navigation shell surrounds every non-Home page. Home owns its own rail.
dashboard = DASHBOARD.read_text(encoding="utf-8")
provider_pos = dashboard.find("LocalGlassBackdrop provides")
when_pos = dashboard.find("when (currentTab)", provider_pos)
if provider_pos < 0 or when_pos < 0:
    raise SystemExit("Dashboard currentTab content host was not found.")
if "NWC STRATA GLOBAL SECTION RAIL" not in dashboard:
    open_pos = dashboard.find("{", when_pos)
    if open_pos < 0:
        raise SystemExit("Dashboard currentTab block is malformed.")
    depth = 0
    i = open_pos
    quote = None
    triple = False
    escaped = False
    line_comment = False
    block_comment = False
    close_pos = -1
    while i < len(dashboard):
        if line_comment:
            if dashboard[i] == "\n":
                line_comment = False
            i += 1
            continue
        if block_comment:
            if dashboard.startswith("*/", i):
                block_comment = False
                i += 2
            else:
                i += 1
            continue
        if quote is not None:
            if triple:
                if dashboard.startswith('"""', i):
                    quote = None
                    triple = False
                    i += 3
                else:
                    i += 1
                continue
            ch = dashboard[i]
            if escaped:
                escaped = False
            elif ch == "\\\\":
                escaped = True
            elif ch == quote:
                quote = None
            i += 1
            continue
        if dashboard.startswith("//", i):
            line_comment = True
            i += 2
            continue
        if dashboard.startswith("/*", i):
            block_comment = True
            i += 2
            continue
        if dashboard.startswith('"""', i):
            quote = '"'
            triple = True
            i += 3
            continue
        ch = dashboard[i]
        if ch in ('"', "'"):
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                close_pos = i
                break
        i += 1
    if close_pos < 0:
        raise SystemExit("Could not match Dashboard currentTab block.")
    original_when = dashboard[when_pos:close_pos + 1]
    wrapper = """// NWC STRATA GLOBAL SECTION RAIL
                Row(Modifier.fillMaxSize()) {
                    if (currentTab != "home" && !launcherSettings.desktopMode) {
                        BLLauncherSidebar(
                            currentTab = currentTab,
                            width = 76.dp,
                            modifier = Modifier.fillMaxHeight(),
                            onNavigate = { destination ->
                                when (destination) {
                                    "mods" -> {
                                        modsInitialType = "mods"
                                        modsBackTab = "home"
                                        currentTab = "mods"
                                    }
                                    else -> currentTab = destination
                                }
                            }
                        )
                    }
                    Box(Modifier.weight(1f).fillMaxHeight()) {
""" + original_when + """
                    }
                }"""
    dashboard = dashboard[:when_pos] + wrapper + dashboard[close_pos + 1:]
    # Replace the launcher wallpaper/video layer with the same native geometric scene.
bg_anchor = """HomeBackground(
                    customFile = if (hasCustomBg) bgFile else null,
                    version = bgVersion,
                    videoFile = if (hasVideoBg && hasCustomBg) bgVideoFile else null,
                    animate = animateBackground,
                    videoVolume = videoVolume,
                    ambient = null,
                    modifier = Modifier.fillMaxSize()
                )"""
if bg_anchor in dashboard:
    dashboard = dashboard.replace(bg_anchor, "NWCGeneratedBackdrop(Modifier.fillMaxSize())", 1)
else:
    # Earlier launcher migrations strip HomeBackground, then normalize the temporary canvas color.
    solid_anchors = (
        "Box(Modifier.fillMaxSize().background(Color(0xFF0B0E13)))",
        "Box(Modifier.fillMaxSize().background(Color(0xFF0D1011)))",
    )
    solid_anchor = next((token for token in solid_anchors if token in dashboard), None)
    if solid_anchor is None:
        raise SystemExit("Dashboard generated-background insertion point was not found.")
    dashboard = dashboard.replace(solid_anchor, "NWCGeneratedBackdrop(Modifier.fillMaxSize())", 1)
DASHBOARD.write_text(dashboard, encoding="utf-8")

# Remove the photo/video picker row: the launcher backdrop is generated by Compose.
settings = SETTINGS.read_text(encoding="utf-8")
background_row = "SettingBackgroundRow(onChange = onChangeBackground)"
if settings.count(background_row) != 1:
    raise SystemExit("Expected one wallpaper picker row in Settings, found " + str(settings.count(background_row)))
settings = settings.replace(
    background_row,
    """Text(
                                    "Фон New World Craft создаётся средствами клиента. Фото и видео не используются.",
                                    color = NWCColors.Muted,
                                    fontSize = 10.sp,
                                    lineHeight = 14.sp
                                )""",
    1
)
SETTINGS.write_text(settings, encoding="utf-8")

# Rebuild the Minecraft overlay content while preserving the original GameActivity parameter contract.
menu = MENU.read_text(encoding="utf-8")
for imp in (
    "androidx.compose.foundation.background",
    "androidx.compose.foundation.border",
    "androidx.compose.foundation.clickable",
    "androidx.compose.foundation.layout.*",
    "androidx.compose.foundation.rememberScrollState",
    "androidx.compose.foundation.shape.RoundedCornerShape",
    "androidx.compose.foundation.verticalScroll",
    "androidx.compose.material3.Icon",
    "androidx.compose.material3.Slider",
    "androidx.compose.material3.Switch",
    "androidx.compose.ui.Alignment",
    "androidx.compose.ui.Modifier",
    "androidx.compose.ui.graphics.Color",
    "androidx.compose.ui.text.font.FontWeight",
    "androidx.compose.ui.unit.dp",
    "androidx.compose.ui.unit.sp",
    "androidx.compose.ui.window.Dialog",
    "androidx.compose.ui.window.DialogProperties",
    "androidx.compose.ui.input.key.Key",
    "androidx.compose.ui.input.key.KeyEventType",
    "androidx.compose.ui.input.key.onPreviewKeyEvent",
    "com.israadev.nuxlauncher.ui.screens.NWCGeneratedBackdrop",
    "com.israadev.nuxlauncher.ui.screens.NWCColors"
):
    menu = add_import(menu, imp)

MENU_BODY = r'''{
    val context = LocalContext.current
    val keyCode by BLClientBMenuHotkey.keyCode.collectAsState()
    var waitingForKey by remember { mutableStateOf(false) }
    var page by remember { mutableStateOf(BMenuPage.HOME) }

    LaunchedEffect(context) { BLClientBMenuHotkey.load(context) }
    DisposableEffect(visible) {
        if (visible) ScreenRecorder.hold(ScreenRecorder.Hold.MENU)
        onDispose {
            if (visible) ScreenRecorder.release(ScreenRecorder.Hold.MENU, delayMs = 350L)
        }
    }
    if (!visible) return

    Dialog(
        onDismissRequest = onDismiss,
        properties = DialogProperties(usePlatformDefaultWidth = false, decorFitsSystemWindows = false)
    ) {
        BoxWithConstraints(
            Modifier.fillMaxSize().background(Color(0xD9080A0B))
                .onPreviewKeyEvent { event ->
                    if (event.type != KeyEventType.KeyDown) false
                    else {
                        val target = when (event.key) {
                            Key.One -> BMenuPage.HOME
                            Key.Two -> BMenuPage.CONTROLS
                            Key.Three -> BMenuPage.DISPLAY
                            Key.Four -> BMenuPage.RECORD
                            Key.Five -> BMenuPage.SESSION
                            Key.Six -> BMenuPage.FEATURES
                            else -> null
                        }
                        when {
                            event.key == Key.Escape -> { onDismiss(); true }
                            target != null -> { page = target; true }
                            else -> false
                        }
                    }
                }.focusable(),
            contentAlignment = Alignment.Center
        ) {
            NWCGeneratedBackdrop(Modifier.fillMaxSize())
            Box(Modifier.fillMaxSize().background(Color(0xB9080A0B)))
            val compact = maxWidth < 720.dp
            val railWidth = if (compact) 76.dp else 180.dp
            Row(
                Modifier.fillMaxWidth(0.96f).widthIn(max = 1120.dp)
                    .heightIn(max = (maxHeight * 0.92f).coerceAtMost(780.dp))
                    .clip(RoundedCornerShape(8.dp))
                    .background(NWCColors.Background)
                    .border(1.dp, NWCColors.BorderStrong, RoundedCornerShape(8.dp))
            ) {
                Column(
                    Modifier.width(railWidth).fillMaxHeight().background(NWCColors.Rail)
                        .padding(horizontal = if (compact) 5.dp else 12.dp, vertical = 12.dp),
                    verticalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    Text("NWC", color = NWCColors.Accent, fontSize = 17.sp,
                        fontWeight = FontWeight.Black, letterSpacing = 1.4.sp,
                        modifier = Modifier.padding(horizontal = 7.dp, vertical = 5.dp))
                    if (!compact) {
                        Text("IN-GAME CONTROL", color = NWCColors.Muted, fontSize = 7.sp,
                            fontWeight = FontWeight.Bold, letterSpacing = 1.2.sp,
                            modifier = Modifier.padding(horizontal = 7.dp))
                        Text(instanceName, color = NWCColors.Text, fontSize = 9.sp,
                            fontWeight = FontWeight.Bold, maxLines = 1,
                            modifier = Modifier.padding(horizontal = 7.dp))
                        Text("Minecraft " + mcVersion, color = NWCColors.Muted, fontSize = 8.sp,
                            modifier = Modifier.padding(horizontal = 7.dp))
                    }
                    Box(Modifier.fillMaxWidth().height(1.dp).background(NWCColors.Border))
                    Column(Modifier.weight(1f).fillMaxWidth().verticalScroll(rememberScrollState()),
                        verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        NWCGMenuTab("Пауза", "01", page == BMenuPage.HOME, compact) { page = BMenuPage.HOME }
                        NWCGMenuTab("Ввод", "02", page == BMenuPage.CONTROLS, compact) { page = BMenuPage.CONTROLS }
                        NWCGMenuTab("Экран", "03", page == BMenuPage.DISPLAY, compact) { page = BMenuPage.DISPLAY }
                        NWCGMenuTab("Запись", "04", page == BMenuPage.RECORD, compact) { page = BMenuPage.RECORD }
                        NWCGMenuTab("Сессия", "05", page == BMenuPage.SESSION, compact) { page = BMenuPage.SESSION }
                        NWCGMenuTab("HUD", "06", page == BMenuPage.FEATURES, compact) { page = BMenuPage.FEATURES }
                    }
                    NWCGMenuAction("Вернуться в игру", "Закрыть панель управления", "ESC", compact) { onDismiss() }
                }
                Column(
                    Modifier.weight(1f).fillMaxHeight().padding(
                        horizontal = if (compact) 11.dp else 22.dp,
                        vertical = if (compact) 10.dp else 17.dp
                    ),
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                            Text(
                                when (page) {
                                    BMenuPage.HOME -> "ПАУЗА / ОБЗОР"
                                    BMenuPage.CONTROLS -> "ВВОД / УПРАВЛЕНИЕ"
                                    BMenuPage.DISPLAY -> "ИЗОБРАЖЕНИЕ / ЭКРАН"
                                    BMenuPage.RECORD -> "ЗАПИСЬ / МЕДИА"
                                    BMenuPage.SESSION -> "СЕССИЯ / ДЕЙСТВИЯ"
                                    BMenuPage.FEATURES -> "HUD / ДАТЧИКИ"
                                },
                                color = NWCColors.Accent, fontSize = 8.sp,
                                fontWeight = FontWeight.Black, letterSpacing = 1.25.sp
                            )
                            Text(instanceName, color = NWCColors.Text, fontSize = 18.sp,
                                fontWeight = FontWeight.Black, maxLines = 1)
                        }
                    }
                    Box(Modifier.fillMaxWidth().height(1.dp).background(NWCColors.Border))
                    Column(
                        Modifier.weight(1f).fillMaxWidth().verticalScroll(rememberScrollState()),
                        verticalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        when (page) {
                            BMenuPage.HOME -> {
                                NWCGMenuSection("БЫСТРЫЙ ДОСТУП")
                                NWCGMenuAction("Параметры Minecraft", "Открыть настройки текущей сборки", "SET", compact) {
                                    onDismiss(); onOpenGameSettings()
                                }
                                NWCGMenuAction("Журнал запуска", "Ошибки и сообщения игрового процесса", "LOG", compact) {
                                    onDismiss(); onOpenConsoleLog()
                                }
                                NWCGMenuSection("КЛАВИША ВЫЗОВА")
                                NWCGMenuAction(
                                    if (waitingForKey) "Ожидаю нажатие клавиши…" else "Назначить клавишу панели",
                                    "Сейчас назначена: " + KeyEvent.keyCodeToString(keyCode),
                                    "CFG", compact
                                ) {
                                    waitingForKey = true
                                    BLClientBMenuHotkey.beginCapture(context) { waitingForKey = false }
                                }
                                                                NWCGMenuHint("Назначение сохраняется между игровыми сессиями. Клавиши Minecraft остаются доступными.")
                            }
                            BMenuPage.CONTROLS -> {
                                NWCGMenuSection("СЕНСОРНЫЙ И ФИЗИЧЕСКИЙ ВВОД")
                                NWCGMenuToggle("Сенсорная раскладка", "Показывать игровые кнопки поверх мира",
                                    controlsVisible) { onToggleControls() }
                                NWCGMenuAction("Редактор раскладки", "Переместить, изменить размер и прозрачность кнопок", "EDIT", compact) {
                                    onDismiss(); onOpenCustomGui()
                                }
                                NWCGMenuAction("Экранная клавиатура", "Открыть ввод текста Android", "IME", compact) {
                                    onDismiss(); onRequestKeyboard()
                                }
                                NWCGMenuSection("СКОРОСТЬ УКАЗАТЕЛЯ")
                                NWCGMenuRange("Чувствительность курсора", settings.cursorSensitivity,
                                    50..300, settings.cursorSensitivity.toString() + "%") { value ->
                                    onUpdateSettings { it.copy(cursorSensitivity = value) }
                                }
                                NWCGMenuRange("Чувствительность камеры", settings.captureSensitivity,
                                    50..300, settings.captureSensitivity.toString() + "%") { value ->
                                    onUpdateSettings { it.copy(captureSensitivity = value) }
                                }
                            }
                            BMenuPage.DISPLAY -> {
                                NWCGMenuSection("ФОРМАТ КАДРА")
                                NWCGMenuToggle("Режим растяжения", "Масштабировать игровое изображение под экран",
                                    stretchEnabled) { onStretchEnabledChange(it) }
                                NWCGMenuRange("Масштаб рендера", resolutionRatio.coerceIn(40, 125),
                                    40..125, resolutionRatio.toString() + "%", !settings.customResolution) {
                                    onResolutionRatioChange(it)
                                }
                                NWCGMenuToggle("Игнорировать вырез экрана",
                                    "Разрешить игровому кадру занимать область у камеры", ignoreNotch) {
                                    onIgnoreNotchChange(it)
                                }
                                if (settings.customResolution) {
                                    NWCGMenuHint("Включено пользовательское разрешение. Ползунок масштаба временно отключён.")
                                }
                                }
                            BMenuPage.RECORD -> {
                                NWCGMenuSection("ЗАПИСЬ ИГРОВОГО ПРОЦЕССА")
                                NWCGMenuAction(
                                    if (ScreenRecorder.isRecording) "Остановить запись" else "Начать запись",
                                    if (ScreenRecorder.isRecording) "Сохранить текущий ролик" else "Записать игровой экран",
                                    if (ScreenRecorder.isRecording) "STOP" else "REC", compact
                                ) { onDismiss(); onToggleRecord() }
                                NWCGMenuSection("ПАРАМЕТРЫ ФАЙЛА")
                                NWCGMenuToggle("Снимать сенсорную раскладку", "Включать экранные кнопки в видео",
                                    settings.recordWithControls) { enabled ->
                                    onUpdateSettings { it.copy(recordWithControls = enabled) }
                                }
                                NWCGMenuToggle("Микрофон", "Добавлять голос в игровую запись",
                                    settings.recordMic) { enabled ->
                                    onUpdateSettings { it.copy(recordMic = enabled) }
                                }
                                NWCGMenuToggle("Защита температуры", "Ограничивать нагрузку при перегреве",
                                    settings.recordThermalGuard) { enabled ->
                                    onUpdateSettings { it.copy(recordThermalGuard = enabled) }
                                }
                                NWCGMenuRange("Частота кадров записи", settings.recordFps.coerceIn(30, 60),
                                    30..60, settings.recordFps.toString() + " FPS", true, 30) { value ->
                                    onUpdateSettings { it.copy(recordFps = if (value < 45) 30 else 60) }
                                }
                            }
                            BMenuPage.SESSION -> {
                                NWCGMenuSection("ТЕКУЩАЯ СЕССИЯ")
                                NWCGMenuInfo("Сборка", instanceName)
                                NWCGMenuInfo("Minecraft", mcVersion)
                                NWCGMenuSection("КОМАНДЫ MINECRAFT")
                                NWCGMenuAction("Чат", "Открыть игровой чат", "T", compact) {
                                    onDismiss(); onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_T)
                                }
                                NWCGMenuAction("Инвентарь", "Открыть инвентарь персонажа", "E", compact) {
                                    onDismiss(); onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_E)
                                }
                                NWCGMenuAction("Список игроков", "Показать игроков на сервере", "TAB", compact) {
                                    onDismiss(); onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_TAB)
                                }
                                NWCGMenuAction("Отладка", "Показать информацию Minecraft", "F3", compact) {
                                    onDismiss(); onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_F3)
                                }
                                NWCGMenuAction("Скриншот", "Сохранить снимок экрана", "F2", compact) {
                                    onDismiss(); onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_F2)
                                }
                                NWCGMenuAction("Завершить игру", "Закрыть текущую сессию Minecraft", "EXIT", compact) {
                                    onExitRequest()
                                }
                            }
                            BMenuPage.FEATURES -> {
                                NWCGMenuSection("ИНФОРМАЦИЯ ПОВЕРХ ИГРЫ")
                                NWCGMenuToggle("FPS HUD", "Частота кадров и системные показатели", showFpsHud) {
                                    onShowFpsHudChange(it)
                                }
                                NWCGMenuToggle("Закрепить HUD", "Не скрывать индикатор при скрытии кнопок", fpsPinned) {
                                    onFpsPinnedChange(it)
                                }
                                NWCGMenuSection("ДАТЧИК ДВИЖЕНИЯ")
                                NWCGMenuToggle("Гироскоп", "Камера реагирует на движение устройства", gyroEnabled) {
                                    onGyroEnabledChange(it)
                                }
                                NWCGMenuToggle("Инверсия по вертикали", "Поменять направление оси Y", gyroInvertY) {
                                    onGyroInvertYChange(it)
                                }
                                NWCGMenuRange("Чувствительность гироскопа",
                                    gyroSensitivity.coerceIn(25, 400), 25..400,
                                    gyroSensitivity.toString() + "%") { onGyroSensitivityChange(it) }
                                NWCGMenuRange("Сглаживание", gyroSmoothing.coerceIn(0, 100), 0..100,
                                    gyroSmoothing.toString() + "%") { onGyroSmoothingChange(it) }
                                NWCGMenuHint(
                                    if (gyroSupported) {
                                        if (gyroSoftware) "Используется программный режим датчика."
                                        else "Доступен аппаратный гироскоп."
                                    } else "Датчик не обнаружен."
                                )
                            }
                        }
                    }
                    Text("NWC   /   IN-GAME TOOLKIT   •   1–6 ДЛЯ ПЕРЕКЛЮЧЕНИЯ",
                        color = NWCColors.Muted.copy(alpha = 0.62f), fontSize = 7.sp,
                        fontWeight = FontWeight.Bold, letterSpacing = 0.7.sp)
                }
            }
        }
    }
}'''

menu = replace_function_body(menu, "BLClientBMenu", MENU_BODY)

MENU_HELPERS = r'''
@Composable
private fun NWCGMenuTab(label: String, number: String, selected: Boolean, compact: Boolean, onClick: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(4.dp))
            .background(if (selected) NWCColors.SurfaceActive else Color.Transparent)
            .border(if (selected) 1.dp else 0.dp,
                if (selected) NWCColors.BorderStrong else Color.Transparent, RoundedCornerShape(4.dp))
            .clickable(onClick = onClick).padding(horizontal = 7.dp, vertical = 9.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Text(number, color = if (selected) NWCColors.Accent else NWCColors.Muted,
            fontSize = 8.sp, fontWeight = FontWeight.Black)
        if (!compact) {
            Spacer(Modifier.width(9.dp))
            Text(label, color = if (selected) NWCColors.Text else NWCColors.Muted,
                fontSize = 9.sp, fontWeight = if (selected) FontWeight.Black else FontWeight.Medium,
                maxLines = 1)
        }
    }
}

@Composable
private fun NWCGMenuSection(label: String) {
    Text(label, color = NWCColors.Accent, fontSize = 8.sp,
        fontWeight = FontWeight.Black, letterSpacing = 1.15.sp,
        modifier = Modifier.padding(top = 5.dp, bottom = 1.dp))
}

@Composable
private fun NWCGMenuHint(text: String) {
    Text(text, color = NWCColors.Muted, fontSize = 8.sp, lineHeight = 12.sp,
        modifier = Modifier.fillMaxWidth().padding(vertical = 5.dp))
}

@Composable
private fun NWCGMenuInfo(label: String, value: String) {
    Row(Modifier.fillMaxWidth().background(NWCColors.Surface, RoundedCornerShape(4.dp))
        .padding(horizontal = 10.dp, vertical = 9.dp), verticalAlignment = Alignment.CenterVertically) {
        Text(label, color = NWCColors.Muted, fontSize = 9.sp, modifier = Modifier.weight(1f))
        Text(value, color = NWCColors.Text, fontSize = 9.sp, fontWeight = FontWeight.Bold)
    }
}

@Composable
private fun NWCGMenuAction(title: String, subtitle: String, key: String, compact: Boolean, onClick: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(4.dp))
            .background(NWCColors.Surface).border(1.dp, NWCColors.Border, RoundedCornerShape(4.dp))
            .clickable(onClick = onClick).padding(horizontal = 10.dp, vertical = 9.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(title, color = NWCColors.Text, fontSize = 9.sp, fontWeight = FontWeight.Bold,
                maxLines = 1, overflow = TextOverflow.Ellipsis)
            if (!compact) Text(subtitle, color = NWCColors.Muted, fontSize = 7.5.sp,
                maxLines = 2, overflow = TextOverflow.Ellipsis)
        }
        Spacer(Modifier.width(9.dp))
        Text(key, color = NWCColors.Accent, fontSize = 8.sp, fontWeight = FontWeight.Black)
    }
}

@Composable
private fun NWCGMenuToggle(title: String, subtitle: String, checked: Boolean, onChange: (Boolean) -> Unit) {
    Row(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(4.dp))
            .background(NWCColors.Surface).border(1.dp, NWCColors.Border, RoundedCornerShape(4.dp))
            .toggleable(value = checked, role = Role.Switch, onValueChange = onChange)
            .padding(horizontal = 10.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Column(Modifier.weight(1f).padding(vertical = 4.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(title, color = NWCColors.Text, fontSize = 9.sp, fontWeight = FontWeight.Bold)
            Text(subtitle, color = NWCColors.Muted, fontSize = 7.5.sp, lineHeight = 11.sp)
        }
        Switch(checked = checked, onCheckedChange = null)
    }
}

@Composable
private fun NWCGMenuRange(
    title: String,
    value: Int,
    range: IntRange,
    display: String,
    enabled: Boolean = true,
    steps: Int = 0,
    onValueChange: (Int) -> Unit
) {
    Column(Modifier.fillMaxWidth().background(NWCColors.Surface, RoundedCornerShape(4.dp))
        .border(1.dp, NWCColors.Border, RoundedCornerShape(4.dp))
        .padding(horizontal = 10.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Text(title, color = NWCColors.Text, fontSize = 9.sp, fontWeight = FontWeight.Bold,
                modifier = Modifier.weight(1f))
            Text(display, color = NWCColors.Accent, fontSize = 9.sp, fontWeight = FontWeight.Black)
        }
        Slider(
            value = value.coerceIn(range.first, range.last).toFloat(),
            onValueChange = { onValueChange(it.roundToInt()) },
            valueRange = range.first.toFloat()..range.last.toFloat(),
            steps = steps,
            enabled = enabled
        )
    }
}
'''
# Keep existing keyboard capture/runtime helper classes and append our unique menu components once.
for imp in (
    "androidx.compose.foundation.selection.toggleable",
    "androidx.compose.ui.semantics.Role",
    "androidx.compose.ui.text.style.TextOverflow",
    "kotlin.math.roundToInt"
):
    menu = add_import(menu, imp)
if "private fun NWCGMenuTab(" not in menu:
    menu += "\n\n" + MENU_HELPERS
MENU.write_text(menu, encoding="utf-8")

# Give every old page/dialog the same new global tokens where it had retained Aurora/Neo hex colors.
# New source files above intentionally use direct STRATA values and are written after the conversion.
VERSION_FILE.write_text("1.2.04\n", encoding="utf-8")

# Remove stale photo layers only; the user-selected app icon is intentionally retained.
photo_tokens = (
    "R.drawable.bounty_background_primary", "R.drawable.bounty_background_secondary",
    "R.drawable.bl_room_reference", "R.drawable.bl_loading_background"
)
for path in JAVA.rglob("*.kt"):
    text = path.read_text(encoding="utf-8", errors="replace")
    if any(token in text for token in photo_tokens):
        raise SystemExit("Unexpected photo drawable reference remains: " + str(path))

print("NWC 1.2.04 STRATA applied.")
print("Replaced Home, versions registry, navigation rail, common design system and in-game menu.")
print("Preserved GameActivity callbacks, runtime actions, keyboard hotkeys and old app icon.")
print("No photo/video backgrounds are referenced. Restyled legacy Kotlin sources:", restyled)
