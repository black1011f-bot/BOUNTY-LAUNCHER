#!/usr/bin/env python3
"""NWC 1.2.03 Aurora: original interface and native, photo-free backgrounds."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
SCREENS = JAVA / "ui/screens"
HOME = SCREENS / "BLHomeScene.kt"
DESIGN = SCREENS / "BLDesignSystem.kt"
MENU = JAVA / "BLClientBMenu.kt"
THEME = JAVA / "ui/theme/AmberTheme.kt"
AMBER_UI = JAVA / "ui/theme/AmberUi.kt"

for p in (APP, JAVA, SCREENS, HOME, MENU, THEME):
    if not p.exists():
        raise SystemExit("Required source missing: " + str(p))

def add_import(source, package):
    line = "import " + package
    if line not in source:
        idx = source.find("\n")
        if idx < 0:
            raise SystemExit("Malformed Kotlin source")
        source = source[:idx + 1] + "\n" + line + "\n" + source[idx + 1:]
    return source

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
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

object NWCColors {
    val Background = Color(0xFF080D18)
    val BackgroundDeep = Color(0xFF050A14)
    val Surface = Color(0xFF111B2B)
    val SurfaceRaised = Color(0xFF1A2940)
    val SurfaceActive = Color(0xFF18364A)
    val Border = Color(0xFF2A415E)
    val BorderStrong = Color(0xFF49617E)
    val Accent = Color(0xFF61E6FF)
    val AccentSoft = Color(0xFFD5F9FF)
    val AccentSecondary = Color(0xFFA694FF)
    val AccentDark = Color(0xFF071923)
    val Text = Color(0xFFF5F8FF)
    val Muted = Color(0xFF9DAFC8)
    val Danger = Color(0xFFFF7089)
    val Success = Color(0xFF44DDB5)
}

/** Aurora art is generated natively; no wallpaper bitmap or video is loaded. */
@Composable
fun NWCGeneratedBackdrop(modifier: Modifier = Modifier) {
    Canvas(modifier = modifier.fillMaxSize()) {
        val w = size.width
        val h = size.height
        drawRect(Brush.linearGradient(
            listOf(NWCColors.BackgroundDeep, Color(0xFF0B1730), NWCColors.Background),
            start = Offset.Zero, end = Offset(w, h)
        ))
        val radius = minOf(w, h) * 0.78f
        drawCircle(Brush.radialGradient(
            listOf(Color(0x4543CFFF), Color(0x1843CFFF), Color.Transparent),
            center = Offset(w * 0.91f, h * 0.12f), radius = radius
        ), center = Offset(w * 0.91f, h * 0.12f), radius = radius)
        drawCircle(Brush.radialGradient(
            listOf(Color(0x369B82FF), Color(0x129B82FF), Color.Transparent),
            center = Offset(w * 0.08f, h * 0.88f), radius = radius
        ), center = Offset(w * 0.08f, h * 0.88f), radius = radius)
        val step = 38.dp.toPx()
        val grid = Color(0x0F9DDCFF)
        var x = 0f
        while (x <= w) {
            drawLine(grid, Offset(x, 0f), Offset(x, h), strokeWidth = 0.65.dp.toPx())
            x += step
        }
        var y = 0f
        while (y <= h) {
            drawLine(grid, Offset(0f, y), Offset(w, y), strokeWidth = 0.65.dp.toPx())
            y += step
        }
        drawLine(Color(0x1C61E6FF), Offset(w * 0.70f, 0f), Offset(w, h * 0.32f), strokeWidth = 1.dp.toPx())
        drawLine(Color(0x159B82FF), Offset(0f, h * 0.72f), Offset(w * 0.30f, h), strokeWidth = 1.dp.toPx())
    }
}

fun Modifier.blLiquidGlass(shape: Shape, selected: Boolean = false): Modifier {
    val fill = if (selected) Brush.linearGradient(listOf(Color(0xFF17344A), Color(0xFF11263D)))
        else Brush.linearGradient(listOf(Color(0xF0182940), Color(0xF0101B2D)))
    val edge = if (selected) NWCColors.Accent.copy(alpha = 0.78f) else NWCColors.Border
    return shadow(if (selected) 12.dp else 4.dp, shape, clip = false)
        .clip(shape).background(fill, shape).border(1.dp, edge, shape)
}
fun Modifier.blHomeGlass(shape: Shape, selected: Boolean = false): Modifier = blLiquidGlass(shape, selected)

@Composable
fun BLBrandFont(content: @Composable () -> Unit) {
    CompositionLocalProvider(LocalTextStyle provides LocalTextStyle.current.copy(fontFamily = FontFamily.SansSerif)) {
        content()
    }
}

@Composable
fun BLSectionHeader(
    title: String, subtitle: String, modifier: Modifier = Modifier,
    actionLabel: String? = null, onAction: (() -> Unit)? = null
) {
    Column(modifier.fillMaxWidth().blLiquidGlass(RoundedCornerShape(20.dp), true)
        .padding(horizontal = 18.dp, vertical = 16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text("NWC  /  NEW WORLD CRAFT", color = NWCColors.Accent, fontSize = 8.sp,
            fontWeight = FontWeight.Black, letterSpacing = 1.2.sp)
        Text(title, color = NWCColors.Text, fontSize = 22.sp, lineHeight = 27.sp,
            fontWeight = FontWeight.ExtraBold, maxLines = 2)
        Text(subtitle, color = NWCColors.Muted, fontSize = 10.sp, lineHeight = 15.sp, maxLines = 3)
        if (actionLabel != null && onAction != null) {
            OutlinedButton(onClick = onAction, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp),
                shape = RoundedCornerShape(13.dp),
                border = androidx.compose.foundation.BorderStroke(1.dp, NWCColors.Accent),
                colors = ButtonDefaults.outlinedButtonColors(
                    containerColor = NWCColors.SurfaceRaised, contentColor = NWCColors.Accent
                )) {
                Text(actionLabel, fontSize = 11.sp, fontWeight = FontWeight.Bold, maxLines = 1)
            }
        }
    }
}

@Composable
fun NWCSectionLabel(title: String, subtitle: String? = null, modifier: Modifier = Modifier) {
    Column(modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(3.dp)) {
        Text(title, color = NWCColors.Accent, fontSize = 9.sp, fontWeight = FontWeight.Black, letterSpacing = 0.95.sp)
        if (!subtitle.isNullOrBlank()) Text(subtitle, color = NWCColors.Muted, fontSize = 9.sp, lineHeight = 13.sp)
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
import androidx.compose.foundation.shape.CircleShape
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
import androidx.compose.ui.graphics.Brush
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

private data class NWCDestination(val title: String, val detail: String, val icon: ImageVector, val route: String)

@Composable
fun BLHomeScene(
    instance: Instance?, instances: List<Instance>, selectedInstanceId: String?,
    onSelectInstance: (Instance) -> Unit, isReady: Boolean, account: UserAccount?,
    showSkin: Boolean, skinScale: Float, rendererLabel: String,
    onOpenAbout: () -> Unit, onOpenHelp: () -> Unit, onPickInstance: () -> Unit,
    onPlay: () -> Unit, onRestoreGame: () -> Unit, onCreateInstance: () -> Unit,
    onEditInstance: () -> Unit, onNavigate: (String) -> Unit,
    startInset: Dp, endInset: Dp, modifier: Modifier = Modifier
) {
    @Suppress("UNUSED_VARIABLE")
    val compatibility = listOf(showSkin, skinScale, rendererLabel, startInset, endInset)
    val installed = remember(instances) { instances.filter { it.isDownloaded }.sortedByDescending { it.createdTime } }
    val legacy = instance?.loader?.let {
        it.contains("rust", true) || it.contains("starling", true) || it.contains("horizon", true)
    } ?: false
    val destinations = listOf(
        NWCDestination("Управление", "Кнопки и раскладка", Icons.Outlined.Gamepad, "gui_editor"),
        NWCDestination("Производительность", "FPS и графика", Icons.Outlined.Speed, "fps"),
        NWCDestination("BL-Features", "Игровые инструменты", Icons.Outlined.Extension, "features"),
        NWCDestination("Моды и текстуры", "Дополнения Minecraft", Icons.Outlined.Layers, "mods"),
        NWCDestination("Растяжение", "Формат кадра", Icons.Outlined.AspectRatio, "stretch"),
        NWCDestination("Прицел", "Вид и размер", Icons.Outlined.CenterFocusStrong, "crosshair"),
        NWCDestination("Аккаунты", "Профили и скины", Icons.Outlined.Person, "accounts"),
        NWCDestination("Настройки", "Устройство и клиент", Icons.Outlined.Settings, "settings")
    )
    BoxWithConstraints(modifier.fillMaxSize()) {
        val compact = maxWidth < 660.dp
        NWCGeneratedBackdrop(Modifier.fillMaxSize())
        Column(Modifier.fillMaxWidth().widthIn(max = 1160.dp).align(Alignment.TopCenter)
            .verticalScroll(rememberScrollState())
            .padding(start = (if (compact) 12.dp else 24.dp) + startInset,
                end = (if (compact) 12.dp else 24.dp) + endInset, top = 14.dp, bottom = 24.dp),
            verticalArrangement = Arrangement.spacedBy(15.dp)) {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                Image(painterResource(com.israadev.nuxlauncher.R.drawable.bl_client_icon), "NWC",
                    contentScale = ContentScale.Crop, modifier = Modifier.size(42.dp).clip(RoundedCornerShape(13.dp)))
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Text("NEW WORLD CRAFT", color = NWCColors.Text, fontSize = 13.sp,
                        fontWeight = FontWeight.Black, letterSpacing = 0.85.sp, maxLines = 1)
                    Text("MINECRAFT JAVA  •  AURORA", color = NWCColors.Muted,
                        fontSize = 8.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.sp)
                }
                Surface(Modifier.size(42.dp).clip(RoundedCornerShape(13.dp))
                    .clickable(onClick = { onNavigate("accounts") }).focusable(),
                    shape = RoundedCornerShape(13.dp), color = NWCColors.Surface,
                    border = androidx.compose.foundation.BorderStroke(1.dp, NWCColors.Border)) {
                    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                        Icon(Icons.Outlined.Person, "Аккаунты", tint = NWCColors.Accent, modifier = Modifier.size(19.dp))
                    }
                }
                BLNavigationMenu("home", Modifier.height(42.dp), onNavigate, onOpenAbout)
            }

            Column(Modifier.fillMaxWidth().blLiquidGlass(RoundedCornerShape(25.dp), true)
                .padding(if (compact) 16.dp else 23.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    Row(Modifier.clip(CircleShape).background(Color(0x263AD9FF)).padding(horizontal = 10.dp, vertical = 7.dp),
                        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                        Box(Modifier.size(6.dp).clip(CircleShape).background(NWCColors.Success))
                        Text("ИГРОВАЯ СТАНЦИЯ", color = NWCColors.AccentSoft, fontSize = 8.sp, fontWeight = FontWeight.ExtraBold)
                    }
                    Spacer(Modifier.weight(1f))
                    NWCStatusPill(
                        when {
                            instance == null -> "ВЕРСИЯ НЕ ВЫБРАНА"
                            legacy -> "НЕСОВМЕСТИМЫЙ ЗАГРУЗЧИК"
                            isReady -> "ГОТОВО К ЗАПУСКУ"
                            else -> "ПРОВЕРКА СБОРКИ"
                        }, isReady && !legacy
                    )
                }
                Text("Твой Minecraft.\nТвои правила.", color = NWCColors.Text,
                    fontSize = if (compact) 27.sp else 36.sp, lineHeight = if (compact) 31.sp else 41.sp,
                    fontWeight = FontWeight.Black, letterSpacing = (-0.6).sp)
                Text("Версии, управление и производительность — в одном центре.",
                    color = NWCColors.Muted, fontSize = 11.sp, lineHeight = 16.sp)
                Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(17.dp)).background(Color(0x661A2940))
                    .border(1.dp, NWCColors.Border, RoundedCornerShape(17.dp)).padding(12.dp),
                    verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Icon(Icons.Outlined.ViewInAr, null, tint = NWCColors.Accent, modifier = Modifier.size(24.dp))
                    Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                        Text("АКТИВНАЯ СБОРКА", color = NWCColors.Muted, fontSize = 8.sp, fontWeight = FontWeight.Bold)
                        Text(instance?.name ?: "Сборка не выбрана", color = NWCColors.Text,
                            fontSize = 13.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                        Text(
                            if (instance != null) "Minecraft " + instance.mcVersion + " • " + instance.loader.uppercase()
                            else "Добавь версию Minecraft, чтобы начать игру",
                            color = NWCColors.Muted, fontSize = 9.sp, maxLines = 1, overflow = TextOverflow.Ellipsis
                        )
                    }
                    NWCTextAction("ВЫБРАТЬ", onPickInstance)
                }

                if (compact) {
                    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        NWCPrimaryButton(
                            if (instance == null) "Выбрать версию" else "Играть",
                            if (instance == null) "Открыть каталог версий" else "Запустить Minecraft",
                            if (instance == null) Icons.Outlined.ListAlt else Icons.Outlined.PlayArrow,
                            Modifier.fillMaxWidth(), true, instance == null || !legacy
                        ) { if (instance == null) onPickInstance() else onPlay() }
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            NWCPrimaryButton("Добавить", "Новая сборка", Icons.Outlined.Add,
                                Modifier.weight(1f), onClick = onCreateInstance)
                            NWCPrimaryButton("Восстановить", "Файлы игры", Icons.Outlined.Restore,
                                Modifier.weight(1f), enabled = instance != null && isReady, onClick = onRestoreGame)
                        }
                    }
                } else {
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(9.dp)) {
                        NWCPrimaryButton(
                            if (instance == null) "Выбрать версию" else "Играть",
                            if (instance == null) "Открыть каталог" else "Запустить Minecraft",
                            if (instance == null) Icons.Outlined.ListAlt else Icons.Outlined.PlayArrow,
                            Modifier.weight(1.25f), true, instance == null || !legacy
                        ) { if (instance == null) onPickInstance() else onPlay() }
                        NWCPrimaryButton("Добавить", "Новая сборка", Icons.Outlined.Add,
                            Modifier.weight(0.9f), onClick = onCreateInstance)
                        NWCPrimaryButton("Восстановить", "Файлы игры", Icons.Outlined.Restore,
                            Modifier.weight(0.9f), enabled = instance != null && isReady, onClick = onRestoreGame)
                    }
                }
                if (legacy) Text("Эта сборка использует устаревший загрузчик. Выбери совместимую версию в каталоге.",
                    color = Color(0xFFFFC4A8), fontSize = 9.sp, lineHeight = 14.sp)
            }

            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                    Text("ИНСТРУМЕНТЫ NWC", color = NWCColors.Text, fontSize = 12.sp, fontWeight = FontWeight.ExtraBold)
                    Text("Каждый раздел открывает отдельный рабочий экран.", color = NWCColors.Muted, fontSize = 9.sp)
                }
                Text("01 — 08", color = NWCColors.Accent, fontSize = 9.sp, fontWeight = FontWeight.Black)
            }
            destinations.chunked(if (compact) 2 else 4).forEach { group ->
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(9.dp)) {
                    group.forEach { item ->
                        NWCDestinationTile(item, Modifier.weight(1f)) { onNavigate(item.route) }
                    }
                    repeat((if (compact) 2 else 4) - group.size) { Spacer(Modifier.weight(1f)) }
                }
            }

            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                    Text("УСТАНОВЛЕННЫЕ ВЕРСИИ", color = NWCColors.Text, fontSize = 12.sp, fontWeight = FontWeight.ExtraBold)
                    Text(installed.size.toString() + " сборок на устройстве", color = NWCColors.Muted, fontSize = 9.sp)
                }
                NWCTextAction("Открыть каталог", onPickInstance)
            }
            Column(Modifier.fillMaxWidth().blLiquidGlass(RoundedCornerShape(19.dp)).padding(11.dp),
                verticalArrangement = Arrangement.spacedBy(7.dp)) {
                if (installed.isEmpty()) {
                    Row(Modifier.fillMaxWidth().padding(12.dp), verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        Icon(Icons.Outlined.Download, null, tint = NWCColors.Accent, modifier = Modifier.size(23.dp))
                        Column(Modifier.weight(1f)) {
                            Text("Здесь пока пусто", color = NWCColors.Text, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                            Text("Открой каталог версий и установи Minecraft.", color = NWCColors.Muted, fontSize = 9.sp)
                        }
                        NWCTextAction("Открыть", onPickInstance)
                    }
                } else installed.take(5).forEach { item ->
                    NWCInstalledVersion(item, item.id == selectedInstanceId) { onSelectInstance(item) }
                }
            }
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                NWCFooterAction("Справка", Icons.Outlined.HelpOutline, Modifier.weight(1f), onOpenHelp)
                NWCFooterAction("О клиенте", Icons.Outlined.Info, Modifier.weight(1f), onOpenAbout)
                NWCFooterAction("Изменить сборку", Icons.Outlined.Edit, Modifier.weight(1f), onEditInstance)
            }
            Text("NWC  •  ANDROID  •  ARM64", color = NWCColors.Muted.copy(alpha = 0.62f), fontSize = 8.sp,
                fontWeight = FontWeight.Bold, letterSpacing = 1.1.sp, modifier = Modifier.fillMaxWidth(),
                textAlign = androidx.compose.ui.text.style.TextAlign.Center)
        }
    }
}

@Composable
private fun NWCStatusPill(label: String, positive: Boolean) {
    val c = if (positive) NWCColors.Success else NWCColors.Muted
    Row(Modifier.clip(CircleShape).background(if (positive) Color(0x2639D9B3) else Color(0x262A415E))
        .border(1.dp, c.copy(alpha = 0.4f), CircleShape).padding(horizontal = 9.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(5.dp)) {
        Box(Modifier.size(5.dp).clip(CircleShape).background(c))
        Text(label, color = c, fontSize = 7.sp, fontWeight = FontWeight.ExtraBold)
    }
}

@Composable
private fun NWCPrimaryButton(
    label: String, detail: String, icon: ImageVector, modifier: Modifier = Modifier,
    primary: Boolean = false, enabled: Boolean = true, onClick: () -> Unit
) {
    val shape = RoundedCornerShape(15.dp)
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val scale = animateFloatAsState(if (pressed && enabled) 0.975f else 1f, tween(120), label = "nwc-button-press").value
    Surface(
        modifier.scale(scale).heightIn(min = 66.dp).clip(shape)
            .clickable(interactionSource = interaction, indication = null, enabled = enabled, onClick = onClick)
            .focusable()
            .border(1.dp, if (primary) NWCColors.Accent.copy(alpha = 0.72f) else NWCColors.Border, shape)
            .background(if (primary) Brush.linearGradient(listOf(NWCColors.Accent, Color(0xFF37BDEB)))
                else Brush.linearGradient(listOf(NWCColors.SurfaceRaised, NWCColors.Surface)), shape)
            .padding(8.dp),
        shape = shape, color = Color.Transparent
    ) {
        Column(Modifier.fillMaxWidth(), horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Icon(icon, null, tint = if (primary) NWCColors.AccentDark else if (enabled) NWCColors.Text else NWCColors.Muted,
                modifier = Modifier.size(19.dp))
            Text(label, color = if (primary) NWCColors.AccentDark else NWCColors.Text,
                fontSize = 10.sp, fontWeight = FontWeight.ExtraBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
            Text(detail, color = if (primary) NWCColors.AccentDark.copy(alpha = 0.76f) else NWCColors.Muted,
                fontSize = 7.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
    }
}

@Composable
private fun NWCDestinationTile(item: NWCDestination, modifier: Modifier = Modifier, onClick: () -> Unit) {
    val shape = RoundedCornerShape(16.dp)
    Surface(modifier.heightIn(min = 82.dp).clip(shape).clickable(onClick = onClick).focusable()
        .blLiquidGlass(shape).padding(10.dp), shape = shape, color = Color.Transparent) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Icon(item.icon, null, tint = NWCColors.Accent, modifier = Modifier.size(19.dp))
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                Text(item.title, color = NWCColors.Text, fontSize = 9.sp, fontWeight = FontWeight.Bold,
                    maxLines = 1, overflow = TextOverflow.Ellipsis)
                Text(item.detail, color = NWCColors.Muted, fontSize = 8.sp,
                    maxLines = 2, overflow = TextOverflow.Ellipsis)
            }
            Icon(Icons.Outlined.ChevronRight, null, tint = NWCColors.Muted, modifier = Modifier.size(14.dp))
        }
    }
}

@Composable
private fun NWCInstalledVersion(instance: Instance, selected: Boolean, onClick: () -> Unit) {
    val shape = RoundedCornerShape(13.dp)
    Row(Modifier.fillMaxWidth().heightIn(min = 52.dp).clip(shape)
        .background(if (selected) Color(0x263EDBFF) else Color(0x221A2940))
        .border(1.dp, if (selected) NWCColors.Accent.copy(alpha = 0.55f) else NWCColors.Border, shape)
        .clickable(onClick = onClick).focusable().padding(horizontal = 11.dp, vertical = 9.dp),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(9.dp)) {
        Icon(Icons.Outlined.ListAlt, null, tint = NWCColors.Accent, modifier = Modifier.size(18.dp))
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(instance.name, color = NWCColors.Text, fontSize = 10.sp, fontWeight = FontWeight.Bold,
                maxLines = 1, overflow = TextOverflow.Ellipsis)
            Text("Minecraft " + instance.mcVersion + "  •  " + instance.loader.uppercase(),
                color = NWCColors.Muted, fontSize = 8.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
        if (selected) Text("АКТИВНА", color = NWCColors.Accent, fontSize = 7.sp, fontWeight = FontWeight.Black)
    }
}

@Composable
private fun NWCTextAction(label: String, onClick: () -> Unit) {
    Surface(Modifier.heightIn(min = 40.dp).clip(RoundedCornerShape(10.dp))
        .clickable(onClick = onClick).focusable(), shape = RoundedCornerShape(10.dp),
        color = Color(0x263EDBFF), border = androidx.compose.foundation.BorderStroke(1.dp, NWCColors.Border)) {
        Box(Modifier.padding(horizontal = 10.dp, vertical = 8.dp), contentAlignment = Alignment.Center) {
            Text(label, color = NWCColors.Accent, fontSize = 8.sp, fontWeight = FontWeight.ExtraBold, maxLines = 1)
        }
    }
}

@Composable
private fun NWCFooterAction(label: String, icon: ImageVector, modifier: Modifier = Modifier, onClick: () -> Unit) {
    Row(modifier.heightIn(min = 48.dp).clip(RoundedCornerShape(12.dp)).background(NWCColors.Surface)
        .border(1.dp, NWCColors.Border, RoundedCornerShape(12.dp)).clickable(onClick = onClick).focusable()
        .padding(8.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.Center) {
        Icon(icon, null, tint = NWCColors.Accent, modifier = Modifier.size(14.dp))
        Spacer(Modifier.width(5.dp))
        Text(label, color = NWCColors.Text, fontSize = 8.sp, fontWeight = FontWeight.Bold,
            maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}
'''

# Replace hard-coded old NWC colors in all sections with the new shared palette.
palette = {
    "Color(0xFFD8F36A)": "Color(0xFF61E6FF)", "Color(0xFFE7F8A8)": "Color(0xFFD5F9FF)",
    "Color(0xFF151C0A)": "Color(0xFF071923)", "Color(0xFF293520)": "Color(0xFF18364A)",
    "Color(0xFF536273)": "Color(0xFF49617E)", "Color(0xFF344152)": "Color(0xFF2A415E)",
    "Color(0xFF202936)": "Color(0xFF1A2940)", "Color(0xFF171D26)": "Color(0xFF111B2B)",
    "Color(0xFF111720)": "Color(0xFF0C1422)", "Color(0xFF0B0E13)": "Color(0xFF080D18)",
    "Color(0xFF9DA9B7)": "Color(0xFF9DAFC8)", "Color(0xFFFF7777)": "Color(0xFFFF7089)",
    "Color(0xFFBDEB82)": "Color(0xFF44DDB5)", "Color(0xFF78B8DE)": "Color(0xFF61E6FF)",
    "Color(0xFFEAF8FF)": "Color(0xFFD5F9FF)", "Color(0xFF9BDFFF)": "Color(0xFF61E6FF)"
}
touched = 0
for path in JAVA.rglob("*.kt"):
    old = path.read_text(encoding="utf-8", errors="replace")
    new = old
    for a, b in palette.items():
        new = new.replace(a, b)
    if path.name == "NuxDownloadProgressDialog.kt":
        for a, b in {
            "Color(0xDDF5F8FB)": "Color(0xF0182940)", "Color(0xBFE1ECF3)": "Color(0xE8142134)",
            "Color(0xD2EDF3F7)": "Color(0xF016263A)", "Color(0xC8F5F7F9)": "Color(0xF0182940)",
            "Color(0xA8E7EDF2)": "Color(0xE8142134)", "Color(0xB8EEF2F5)": "Color(0xF016263A)",
            "Color(0xFF171B20)": "Color(0xFFF5F8FF)", "Color(0xFF3F4851)": "Color(0xFF9DAFC8)",
            "Color(0xFF080A0C)": "Color(0xFF61E6FF)", "Color(0xFF4D5862)": "Color(0xFF9DAFC8)",
            "Color(0xFF606A73)": "Color(0xFF8398B5)", "Color(0xFF68737D)": "Color(0xFF9DAFC8)",
            "Color(0xFF101214)": "Color(0xFF61E6FF)", "Color(0xFF111418)": "Color(0xFF61E6FF)",
            "Color(0x28000000)": "Color(0x402A415E)", "Color(0x72FFFFFF)": "Color(0xFF1A2940)"
        }.items():
            new = new.replace(a, b)
    if new != old:
        path.write_text(new, encoding="utf-8")
        touched += 1

theme = THEME.read_text(encoding="utf-8")
amber = r'''object Amber {
    val Ink = Color(0xFF080D18)
    val Yellow = Color(0xFF61E6FF)
    val YellowSoft = Color(0xFFD5F9FF)
    val YellowTint = Color(0x263EDBFF)
    val Panel = Color(0xFF111B2B)
    val Glass = Color(0xFF1A2940)
    val Fill = Color(0xFF1A2940)
    val Line = Color(0xFF2A415E)
    val LineStrong = Color(0xFF49617E)
    val Press = Color(0x263EDBFF)
    val Text = Color(0xFFF5F8FF)
    val TextDim = Color(0xFF9DAFC8)
    val TextFaint = Color(0xFF758AA7)
    val Danger = Color(0xFFFF7089)
    val DangerSoft = Color(0xFFFFA0B1)
    val DangerTint = Color(0x22FF7089)
    val Good = Color(0xFF44DDB5)
}'''
theme, n = re.subn(r"object Amber \{.*?\n\}", amber, theme, count=1, flags=re.S)
if n != 1:
    raise SystemExit("Shared dialog palette not found.")
THEME.write_text(theme, encoding="utf-8")

if AMBER_UI.exists():
    ui = AMBER_UI.read_text(encoding="utf-8")
    accents = r'''val AMBER_ACCENTS = listOf(
    accentOf("aurora", "Aurora", Color(0xFF61E6FF)),
    accentOf("violet", "Violet", Color(0xFFA694FF)),
    accentOf("mint", "Mint", Color(0xFF44DDB5)),
    accentOf("ice", "Ice", Color(0xFFD5F9FF)),
    accentOf("rose", "Rose", Color(0xFFFF849D)),
    accentOf("silver", "Silver", Color(0xFFC4D2E5))
)'''
    ui, n = re.subn(r"val AMBER_ACCENTS = listOf\(.*?\n\)", accents, ui, count=1, flags=re.S)
    if n != 1:
        raise SystemExit("Accent preset declaration not found.")
    ui = ui.replace(
        'val AMBER_QUICK_SOLID_IDS = listOf("navy", "green", "purple", "red", "amber")',
        'val AMBER_QUICK_SOLID_IDS = listOf("aurora", "violet", "mint", "ice", "rose")'
    )
    ui = ui.replace(
        'val AMBER_QUICK_GRADIENT_IDS = listOf("dusk", "dawn", "ocean", "aurora")',
        'val AMBER_QUICK_GRADIENT_IDS = listOf("aurora", "violet", "mint", "rose")'
    )
    AMBER_UI.write_text(ui, encoding="utf-8")

DESIGN.write_text(DESIGN_SOURCE, encoding="utf-8")
HOME.write_text(HOME_SOURCE, encoding="utf-8")

def call_end(source, opening):
    depth, quote, triple, escaped = 0, None, False, False
    i = opening
    while i < len(source):
        if quote is not None:
            if triple:
                if source.startswith('"""', i):
                    quote, triple = None, False
                    i += 3
                    continue
                i += 1
                continue
            ch = source[i]
            if escaped:
                escaped = False
            elif ch == "\\\\":
                escaped = True
            elif ch == quote:
                quote = None
            i += 1
            continue
        if source.startswith('"""', i):
            quote, triple = '"', True
            i += 3
            continue
        ch = source[i]
        if ch in ('"', "'"):
            quote = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise SystemExit("Unbalanced Kotlin Image call.")

photo_tokens = (
    "R.drawable.bounty_background_primary", "R.drawable.bounty_background_secondary",
    "R.drawable.bl_room_reference", "R.drawable.bl_loading_background"
)
removed_layers = 0
for path in JAVA.rglob("*.kt"):
    source = path.read_text(encoding="utf-8", errors="replace")
    changed = False
    for token in photo_tokens:
        while token in source:
            pos = source.find(token)
            start = source.rfind("Image(", 0, pos)
            if start < 0:
                raise SystemExit("Photo reference outside an Image call: " + str(path))
            end = call_end(source, start + len("Image"))
            if pos >= end:
                raise SystemExit("Cannot safely match photo Image call: " + str(path))
            source = source[:start] + "NWCGeneratedBackdrop(Modifier.fillMaxSize())" + source[end:]
            source = add_import(source, "com.israadev.nuxlauncher.ui.screens.NWCGeneratedBackdrop")
            changed = True
            removed_layers += 1
    if changed:
        path.write_text(source, encoding="utf-8")

# A generated native background inside the game menu; all original actions/pages remain intact.
menu = MENU.read_text(encoding="utf-8")
menu = add_import(menu, "com.israadev.nuxlauncher.ui.screens.NWCGeneratedBackdrop")
anchor = """        ) {
            val compactLayout = maxWidth < 640.dp"""
if anchor not in menu:
    raise SystemExit("BL-Menu layout anchor not found.")
menu = menu.replace(anchor, """        ) {
            NWCGeneratedBackdrop(Modifier.fillMaxSize())
            Box(Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.28f)))
            val compactLayout = maxWidth < 640.dp""", 1)
MENU.write_text(menu, encoding="utf-8")

# Delete photo assets from every Android resource density; retain the app icon.
res = APP / "src/main/res"
removed_resources = []
if res.exists():
    for path in list(res.rglob("*")):
        if path.is_file() and path.stem.lower() in {
            "bounty_background_primary", "bounty_background_secondary",
            "bl_room_reference", "bl_loading_background"
        }:
            removed_resources.append(path.name)
            path.unlink()

remaining = []
for path in JAVA.rglob("*.kt"):
    source = path.read_text(encoding="utf-8", errors="replace")
    for token in photo_tokens:
        if token in source:
            remaining.append(str(path) + ": " + token)
if remaining:
    raise SystemExit("Photo references remain:\\n" + "\\n".join(remaining))

home = HOME.read_text(encoding="utf-8")
for token in ("fun BLHomeScene(", "onPlay()", "onRestoreGame", "onCreateInstance",
              "NWCDestination(", "BLNavigationMenu(", "R.drawable.bl_client_icon",
              "NWCGeneratedBackdrop(Modifier.fillMaxSize())"):
    if token not in home:
        raise SystemExit("Home verification failed: " + token)
design = DESIGN.read_text(encoding="utf-8")
for token in ("object NWCColors", "val Accent = Color(0xFF61E6FF)",
              "val AccentSecondary = Color(0xFFA694FF)", "fun NWCGeneratedBackdrop("):
    if token not in design:
        raise SystemExit("Design-system verification failed: " + token)
menu = MENU.read_text(encoding="utf-8")
for token in ("BMenuPage.HOME", "BMenuPage.CONTROLS", "BMenuPage.DISPLAY",
              "BMenuPage.RECORD", "BMenuPage.SESSION", "BMenuPage.FEATURES",
              "onToggleControls", "onStretchEnabledChange", "onShowFpsHudChange",
              "onGyroEnabledChange", "onSendKeycode", "NWCGeneratedBackdrop(Modifier.fillMaxSize())"):
    if token not in menu:
        raise SystemExit("BL-Menu functionality verification failed: " + token)
for page in ("HOME", "CONTROLS", "DISPLAY", "RECORD", "SESSION", "FEATURES"):
    if menu.count("BMenuNavItem(BMenuPage." + page + ",") != 1:
        raise SystemExit("BL-Menu has a duplicate/missing tab: " + page)

# BL_CLIENT_VERSION is versioned in the repository and restored by the release finalizer.
print("NWC 1.2.03 Aurora UI applied: fresh Home, global palette, generated screens and game menu.")
print("Preserved all gameplay callbacks and six BL-Menu pages; no duplicate tabs.")
print("Photo layers removed:", removed_layers, "| photo drawables deleted:", len(removed_resources))
print("Restyled Kotlin files:", touched)
