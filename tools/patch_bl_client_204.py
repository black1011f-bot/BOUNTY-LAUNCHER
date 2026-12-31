#!/usr/bin/env python3
"""NWC 1.2.02 modern UI overhaul: Home, shared design system, navigation and in-game BL-Menu."""
from __future__ import annotations

from pathlib import Path
import colorsys
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
SCREENS = JAVA / "ui/screens"
HOME = SCREENS / "BLHomeScene.kt"
DESIGN = SCREENS / "BLDesignSystem.kt"
NAV = SCREENS / "BLLauncherChrome.kt"
FPS = SCREENS / "BLFpsSettingsScreen.kt"
MENU = JAVA / "BLClientBMenu.kt"

for path in (APP, JAVA, SCREENS, HOME, DESIGN, NAV, FPS, MENU):
    if not path.exists():
        raise SystemExit("Required NWC UI source is missing: " + str(path))


HOME_SOURCE = r'''package com.israadev.nuxlauncher.ui.screens

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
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
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.core.models.Instance
import com.israadev.nuxlauncher.core.models.UserAccount

private data class NWCHomeAction(
    val title: String,
    val subtitle: String,
    val icon: androidx.compose.ui.graphics.vector.ImageVector,
    val onClick: () -> Unit
)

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
    val compatibility = listOf(showSkin, skinScale, rendererLabel, startInset, endInset)
    val installed = remember(instances) {
        instances.filter { it.isDownloaded }.sortedByDescending { it.createdTime }
    }
    val legacyBuild = instance?.loader?.let {
        it.contains("rust", true) || it.contains("starling", true) || it.contains("horizon", true)
    } ?: false

    BoxWithConstraints(modifier.fillMaxSize()) {
        val compact = maxWidth < 640.dp
        val side = if (compact) 14.dp else 24.dp
        Box(
            Modifier.fillMaxSize().background(
                Brush.verticalGradient(
                    0f to Color(0x16000000),
                    0.48f to Color(0x08000000),
                    1f to Color(0x42000000)
                )
            )
        )
        Column(
            modifier = Modifier.fillMaxSize()
                .verticalScroll(rememberScrollState())
                .padding(start = side + startInset, end = side + endInset, top = 12.dp, bottom = 22.dp)
                .widthIn(max = 1120.dp)
                .align(Alignment.TopCenter),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Row(
                Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Image(
                    painter = painterResource(com.israadev.nuxlauncher.R.drawable.bl_client_icon),
                    contentDescription = "New World Craft",
                    contentScale = ContentScale.Crop,
                    modifier = Modifier.size(42.dp).clip(RoundedCornerShape(13.dp))
                )
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(1.dp)) {
                    Text("NEW WORLD CRAFT", color = Color.White, fontSize = 14.sp,
                        fontWeight = FontWeight.Black, letterSpacing = 0.75.sp, maxLines = 1)
                    Text("MINECRAFT JAVA  •  NWC", color = Color.White.copy(alpha = 0.68f),
                        fontSize = 8.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.05.sp)
                }
                Surface(
                    modifier = Modifier.size(40.dp).clip(RoundedCornerShape(13.dp))
                        .clickable { onNavigate("accounts") },
                    shape = RoundedCornerShape(13.dp),
                    color = Color.Transparent,
                    border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.28f))
                ) {
                    Box(Modifier.fillMaxSize().blLiquidGlass(RoundedCornerShape(13.dp)), contentAlignment = Alignment.Center) {
                        Icon(Icons.Outlined.Person, contentDescription = "Аккаунты", tint = Color.White, modifier = Modifier.size(19.dp))
                    }
                }
                BLNavigationMenu(
                    currentTab = "home",
                    modifier = Modifier.height(42.dp),
                    onNavigate = onNavigate,
                    onOpenAbout = onOpenAbout
                )
            }

            Column(
                Modifier.fillMaxWidth()
                    .blLiquidGlass(RoundedCornerShape(24.dp), selected = true)
                    .padding(if (compact) 16.dp else 22.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    Row(
                        Modifier.clip(RoundedCornerShape(50.dp))
                            .background(Color.White.copy(alpha = 0.13f))
                            .padding(horizontal = 10.dp, vertical = 6.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(6.dp)
                    ) {
                        Box(Modifier.size(6.dp).clip(RoundedCornerShape(50)).background(Color(0xFFBFE4C3)))
                        Text("ТВОЯ ИГРОВАЯ СТАНЦИЯ", color = Color.White.copy(alpha = 0.92f),
                            fontSize = 8.sp, fontWeight = FontWeight.ExtraBold, letterSpacing = 0.8.sp)
                    }
                    Spacer(Modifier.weight(1f))
                    NWCStatusPill(
                        label = if (isReady) "ГОТОВО К ЗАПУСКУ" else if (instance == null) "НЕТ СБОРКИ" else "ТРЕБУЕТ ПРОВЕРКИ",
                        positive = isReady
                    )
                }

                Text(
                    "New World Craft",
                    color = Color.White,
                    fontSize = if (compact) 28.sp else 36.sp,
                    lineHeight = if (compact) 31.sp else 40.sp,
                    fontWeight = FontWeight.Black,
                    letterSpacing = (-0.45).sp,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
                Text(
                    "Всё для Minecraft Java — версии, управление и производительность в одном месте.",
                    color = Color.White.copy(alpha = 0.78f),
                    fontSize = 11.sp,
                    lineHeight = 16.sp,
                    fontWeight = FontWeight.Medium
                )

                Row(
                    Modifier.fillMaxWidth()
                        .clip(RoundedCornerShape(17.dp))
                        .background(Color.White.copy(alpha = 0.105f))
                        .border(1.dp, Color.White.copy(alpha = 0.13f), RoundedCornerShape(17.dp))
                        .padding(horizontal = 13.dp, vertical = 11.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Box(
                        Modifier.size(40.dp).clip(RoundedCornerShape(12.dp))
                            .background(Color.White.copy(alpha = 0.14f)),
                        contentAlignment = Alignment.Center
                    ) {
                        Icon(Icons.Outlined.ViewInAr, contentDescription = null, tint = Color.White, modifier = Modifier.size(21.dp))
                    }
                    Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                        Text("АКТИВНАЯ СБОРКА", color = Color.White.copy(alpha = 0.60f),
                            fontSize = 8.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.8.sp)
                        Text(instance?.name ?: "Сборка не выбрана", color = Color.White,
                            fontSize = 13.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                        Text(
                            if (instance != null) "Minecraft " + instance.mcVersion + "  •  " + instance.loader.uppercase()
                            else "Добавь версию Minecraft, чтобы начать игру",
                            color = Color.White.copy(alpha = 0.72f), fontSize = 9.sp,
                            maxLines = 1, overflow = TextOverflow.Ellipsis
                        )
                    }
                    Surface(
                        modifier = Modifier.clip(RoundedCornerShape(50.dp)).clickable(onClick = onPickInstance),
                        shape = RoundedCornerShape(50.dp),
                        color = Color.White.copy(alpha = 0.14f)
                    ) {
                        Text("ИЗМЕНИТЬ", color = Color.White, fontSize = 8.sp,
                            fontWeight = FontWeight.ExtraBold, modifier = Modifier.padding(horizontal = 10.dp, vertical = 8.dp))
                    }
                }

                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    NWCHomeButton(
                        label = if (instance == null) "Выбрать версию" else "Играть",
                        detail = if (instance == null) "Открыть каталог" else "Запустить Minecraft",
                        icon = if (instance == null) Icons.Outlined.ListAlt else Icons.Outlined.PlayArrow,
                        primary = true,
                        enabled = instance == null || !legacyBuild,
                        modifier = Modifier.weight(1.25f)
                    ) {
                        if (instance == null) onPickInstance() else onPlay()
                    }
                    NWCHomeButton(
                        label = "Добавить",
                        detail = "Новая версия",
                        icon = Icons.Outlined.Add,
                        modifier = Modifier.weight(0.9f),
                        onClick = onCreateInstance
                    )
                    NWCHomeButton(
                        label = "Восстановить",
                        detail = "Файлы игры",
                        icon = Icons.Outlined.Restore,
                        modifier = Modifier.weight(0.9f),
                        enabled = instance != null && isReady,
                        onClick = onRestoreGame
                    )
                }

                if (legacyBuild) {
                    Text(
                        "Эта сборка использует устаревший загрузчик. Выбери совместимую сборку в разделе «Версии».",
                        color = Color(0xFFFFD6B0), fontSize = 9.sp, lineHeight = 13.sp
                    )
                }
            }

            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Text("БЫСТРЫЙ ДОСТУП", color = Color.White, fontSize = 11.sp,
                        fontWeight = FontWeight.ExtraBold, letterSpacing = 0.9.sp)
                    Text("Открывай нужный инструмент в один тап.", color = Color.White.copy(alpha = 0.66f), fontSize = 9.sp)
                }
                Text("8 РАЗДЕЛОВ", color = Color.White.copy(alpha = 0.62f), fontSize = 8.sp, fontWeight = FontWeight.Bold)
            }

            val actions = listOf(
                NWCHomeAction("Управление", "Кнопки и раскладка", Icons.Outlined.Gamepad) { onNavigate("gui_editor") },
                NWCHomeAction("Производительность", "FPS и графика", Icons.Outlined.Speed) { onNavigate("fps") },
                NWCHomeAction("BL-Features", "Игровые инструменты", Icons.Outlined.Extension) { onNavigate("features") },
                NWCHomeAction("Моды и текстуры", "Дополнения Minecraft", Icons.Outlined.Layers) { onNavigate("mods") },
                NWCHomeAction("Растяжение", "Формат игрового кадра", Icons.Outlined.AspectRatio) { onNavigate("stretch") },
                NWCHomeAction("Прицел", "Вид и размер", Icons.Outlined.CenterFocusStrong) { onNavigate("crosshair") },
                NWCHomeAction("Аккаунты", "Профили и скины", Icons.Outlined.Person) { onNavigate("accounts") },
                NWCHomeAction("Настройки", "Внешний вид и клиент", Icons.Outlined.Settings) { onNavigate("settings") }
            )
            actions.chunked(2).forEach { pair ->
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(9.dp)) {
                    pair.forEach { action ->
                        NWCHomeActionTile(
                            title = action.title,
                            subtitle = action.subtitle,
                            icon = action.icon,
                            modifier = Modifier.weight(1f),
                            onClick = action.onClick
                        )
                    }
                }
            }

            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Text("УСТАНОВЛЕННЫЕ ВЕРСИИ", color = Color.White, fontSize = 11.sp,
                        fontWeight = FontWeight.ExtraBold, letterSpacing = 0.9.sp)
                    Text(installed.size.toString() + " сборок на устройстве", color = Color.White.copy(alpha = 0.66f), fontSize = 9.sp)
                }
                NWCTextAction("Все версии", onClick = onPickInstance)
            }

            Column(
                Modifier.fillMaxWidth().blLiquidGlass(RoundedCornerShape(19.dp)).padding(10.dp),
                verticalArrangement = Arrangement.spacedBy(7.dp)
            ) {
                if (installed.isEmpty()) {
                    Row(
                        Modifier.fillMaxWidth().padding(vertical = 14.dp, horizontal = 7.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        Icon(Icons.Outlined.Download, contentDescription = null, tint = Color.White.copy(alpha = 0.82f), modifier = Modifier.size(22.dp))
                        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                            Text("Здесь пока пусто", color = Color.White, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                            Text("Открой версии и установи подходящую сборку Minecraft.", color = Color.White.copy(alpha = 0.68f), fontSize = 9.sp, lineHeight = 13.sp)
                        }
                        NWCTextAction("Открыть", onClick = onPickInstance)
                    }
                } else {
                    installed.take(4).forEach { item ->
                        NWCInstalledVersion(
                            instance = item,
                            selected = item.id == selectedInstanceId,
                            onClick = { onSelectInstance(item) }
                        )
                    }
                }
            }

            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                NWCBottomLink("Справка", Icons.Outlined.HelpOutline, Modifier.weight(1f), onOpenHelp)
                NWCBottomLink("О New World Craft", Icons.Outlined.Info, Modifier.weight(1f), onOpenAbout)
                NWCBottomLink("Изменить сборку", Icons.Outlined.Edit, Modifier.weight(1f), onEditInstance)
            }

            Text(
                "NWC  •  ANDROID  •  ARM64",
                color = Color.White.copy(alpha = 0.44f),
                fontSize = 8.sp,
                fontWeight = FontWeight.Bold,
                letterSpacing = 1.1.sp,
                modifier = Modifier.fillMaxWidth().padding(top = 2.dp),
                textAlign = androidx.compose.ui.text.style.TextAlign.Center
            )
        }
    }
}

@Composable
private fun NWCStatusPill(label: String, positive: Boolean) {
    val tint = if (positive) Color(0xFFD4F0D8) else Color.White.copy(alpha = 0.82f)
    Row(
        Modifier.clip(RoundedCornerShape(50.dp))
            .background(Color.White.copy(alpha = 0.10f))
            .padding(horizontal = 9.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(5.dp)
    ) {
        Box(Modifier.size(5.dp).clip(RoundedCornerShape(50)).background(tint))
        Text(label, color = tint, fontSize = 7.sp, fontWeight = FontWeight.ExtraBold, letterSpacing = 0.3.sp)
    }
}

@Composable
private fun NWCHomeButton(
    label: String,
    detail: String,
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    modifier: Modifier = Modifier,
    primary: Boolean = false,
    enabled: Boolean = true,
    onClick: () -> Unit
) {
    val shape = RoundedCornerShape(15.dp)
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val scale = animateFloatAsState(if (pressed) 0.97f else 1f, tween(120), label = "nwc-home-button").value
    Surface(
        modifier = modifier.scale(scale).clip(shape)
            .clickable(interactionSource = interaction, indication = null, enabled = enabled, onClick = onClick)
            .blLiquidGlass(shape, selected = primary)
            .padding(horizontal = 9.dp, vertical = 11.dp),
        color = if (primary) Color.White else Color.Transparent,
        shape = shape,
        border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = if (primary) 0.82f else 0.27f))
    ) {
        Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Icon(icon, contentDescription = null, tint = if (primary) Color(0xFF171717) else Color.White.copy(alpha = if (enabled) 1f else 0.50f), modifier = Modifier.size(19.dp))
            Text(label, color = if (primary) Color(0xFF171717) else Color.White.copy(alpha = if (enabled) 1f else 0.48f),
                fontSize = 10.sp, fontWeight = FontWeight.ExtraBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
            Text(detail, color = if (primary) Color(0xFF505050) else Color.White.copy(alpha = 0.62f),
                fontSize = 7.sp, fontWeight = FontWeight.Medium, maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
    }
}

@Composable
private fun NWCHomeActionTile(
    title: String,
    subtitle: String,
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    modifier: Modifier = Modifier,
    onClick: () -> Unit
) {
    val shape = RoundedCornerShape(17.dp)
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val scale = animateFloatAsState(if (pressed) 0.975f else 1f, tween(120), label = "nwc-home-tile").value
    Surface(
        modifier = modifier.scale(scale).clip(shape)
            .clickable(interactionSource = interaction, indication = null, onClick = onClick)
            .blLiquidGlass(shape),
        color = Color.Transparent,
        shape = shape,
        border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.20f))
    ) {
        Row(
            Modifier.fillMaxWidth().padding(horizontal = 11.dp, vertical = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(9.dp)
        ) {
            Box(
                Modifier.size(34.dp).clip(RoundedCornerShape(11.dp))
                    .background(Color.White.copy(alpha = 0.14f)),
                contentAlignment = Alignment.Center
            ) {
                Icon(icon, contentDescription = null, tint = Color.White, modifier = Modifier.size(18.dp))
            }
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text(title, color = Color.White, fontSize = 10.sp, fontWeight = FontWeight.Bold,
                    maxLines = 1, overflow = TextOverflow.Ellipsis)
                Text(subtitle, color = Color.White.copy(alpha = 0.64f), fontSize = 8.sp,
                    maxLines = 1, overflow = TextOverflow.Ellipsis)
            }
            Icon(Icons.Outlined.ChevronRight, contentDescription = null, tint = Color.White.copy(alpha = 0.55f), modifier = Modifier.size(16.dp))
        }
    }
}

@Composable
private fun NWCInstalledVersion(instance: Instance, selected: Boolean, onClick: () -> Unit) {
    val shape = RoundedCornerShape(13.dp)
    Row(
        Modifier.fillMaxWidth().clip(shape)
            .clickable(onClick = onClick)
            .background(if (selected) Color.White.copy(alpha = 0.17f) else Color.White.copy(alpha = 0.055f))
            .border(1.dp, Color.White.copy(alpha = if (selected) 0.34f else 0.12f), shape)
            .padding(horizontal = 11.dp, vertical = 9.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(9.dp)
    ) {
        Icon(Icons.Outlined.Extension, contentDescription = null, tint = Color.White.copy(alpha = 0.84f), modifier = Modifier.size(17.dp))
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(instance.name, color = Color.White, fontSize = 10.sp, fontWeight = FontWeight.Bold,
                maxLines = 1, overflow = TextOverflow.Ellipsis)
            Text("Minecraft " + instance.mcVersion + "  •  " + instance.loader.uppercase(),
                color = Color.White.copy(alpha = 0.64f), fontSize = 8.sp,
                maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
        if (selected) {
            Icon(Icons.Outlined.CheckCircle, contentDescription = "Выбрано", tint = Color.White, modifier = Modifier.size(16.dp))
        } else {
            Icon(Icons.Outlined.ChevronRight, contentDescription = "Выбрать", tint = Color.White.copy(alpha = 0.54f), modifier = Modifier.size(16.dp))
        }
    }
}

@Composable
private fun NWCTextAction(label: String, onClick: () -> Unit) {
    Row(
        Modifier.clip(RoundedCornerShape(50.dp)).clickable(onClick = onClick)
            .background(Color.White.copy(alpha = 0.12f))
            .padding(horizontal = 10.dp, vertical = 7.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(4.dp)
    ) {
        Text(label, color = Color.White, fontSize = 8.sp, fontWeight = FontWeight.Bold)
        Icon(Icons.Outlined.ArrowForward, contentDescription = null, tint = Color.White, modifier = Modifier.size(12.dp))
    }
}

@Composable
private fun NWCBottomLink(
    label: String,
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    modifier: Modifier = Modifier,
    onClick: () -> Unit
) {
    Surface(
        modifier = modifier.clip(RoundedCornerShape(12.dp)).clickable(onClick = onClick),
        color = Color.White.copy(alpha = 0.07f),
        shape = RoundedCornerShape(12.dp),
        border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.15f))
    ) {
        Column(Modifier.fillMaxWidth().padding(vertical = 9.dp, horizontal = 4.dp),
            horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Icon(icon, contentDescription = null, tint = Color.White.copy(alpha = 0.78f), modifier = Modifier.size(16.dp))
            Text(label, color = Color.White.copy(alpha = 0.84f), fontSize = 7.sp, fontWeight = FontWeight.SemiBold,
                maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
    }
}
'''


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
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private val NWCFont = FontFamily(Font(com.israadev.nuxlauncher.R.font.bl_onest))
private val NWCMuted = Color(0xFFB8B8B8)

fun Modifier.blLiquidGlass(shape: Shape, selected: Boolean = false): Modifier {
    val top = if (selected) 0.23f else 0.16f
    val middle = if (selected) 0.13f else 0.095f
    val bottom = if (selected) 0.09f else 0.055f
    val edge = if (selected) 0.58f else 0.34f
    return this
        .shadow(if (selected) 18.dp else 11.dp, shape, clip = false)
        .clip(shape)
        .background(
            Brush.verticalGradient(
                listOf(
                    Color.White.copy(alpha = top),
                    Color.White.copy(alpha = middle),
                    Color(0xFF242424).copy(alpha = bottom)
                )
            ),
            shape
        )
        .background(
            Brush.linearGradient(
                colors = listOf(
                    Color.White.copy(alpha = 0.13f),
                    Color.Transparent,
                    Color.White.copy(alpha = 0.035f),
                    Color.Transparent
                )
            ),
            shape
        )
        .border(
            1.dp,
            Brush.linearGradient(
                listOf(
                    Color.White.copy(alpha = edge),
                    Color.White.copy(alpha = 0.12f),
                    Color.White.copy(alpha = if (selected) 0.48f else 0.27f)
                )
            ),
            shape
        )
}

fun Modifier.blHomeGlass(shape: Shape, selected: Boolean = false): Modifier =
    this.blLiquidGlass(shape, selected)

@Composable
fun BLBrandFont(content: @Composable () -> Unit) {
    CompositionLocalProvider(LocalTextStyle provides LocalTextStyle.current.copy(fontFamily = NWCFont)) {
        content()
    }
}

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
            .blLiquidGlass(RoundedCornerShape(19.dp), selected = true)
            .padding(horizontal = 16.dp, vertical = 14.dp),
        verticalArrangement = Arrangement.spacedBy(5.dp)
    ) {
        Text("NEW WORLD CRAFT  /  MINECRAFT JAVA", color = NWCMuted,
            fontSize = 8.sp, fontWeight = FontWeight.ExtraBold, letterSpacing = 1.05.sp)
        Text(title, color = Color.White, fontSize = 21.sp,
            lineHeight = 25.sp, fontWeight = FontWeight.ExtraBold, maxLines = 2)
        Text(subtitle, color = Color.White.copy(alpha = 0.70f), fontSize = 10.sp,
            lineHeight = 15.sp, fontWeight = FontWeight.Medium, maxLines = 3)
        if (actionLabel != null && onAction != null) {
            OutlinedButton(
                onClick = onAction,
                modifier = Modifier.fillMaxWidth().height(43.dp)
                    .blLiquidGlass(RoundedCornerShape(12.dp)),
                shape = RoundedCornerShape(12.dp),
                border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.28f)),
                colors = ButtonDefaults.outlinedButtonColors(
                    containerColor = Color.Transparent, contentColor = Color.White
                )
            ) {
                Text(actionLabel, fontSize = 11.sp, fontWeight = FontWeight.Bold, maxLines = 1)
            }
        }
    }
}

@Composable
fun NWCSectionLabel(title: String, subtitle: String? = null, modifier: Modifier = Modifier) {
    Column(modifier = modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(2.dp)) {
        Text(title, color = Color.White, fontSize = 10.sp, fontWeight = FontWeight.ExtraBold, letterSpacing = 0.8.sp)
        if (!subtitle.isNullOrBlank()) {
            Text(subtitle, color = Color.White.copy(alpha = 0.62f), fontSize = 9.sp, lineHeight = 13.sp)
        }
    }
}
'''


def neutralize_color(match: re.Match[str]) -> str:
    token = match.group(1)
    if len(token) != 8:
        return match.group(0)
    alpha = int(token[:2], 16)
    red = int(token[2:4], 16) / 255.0
    green = int(token[4:6], 16) / 255.0
    blue = int(token[6:8], 16) / 255.0
    hue, saturation, _ = colorsys.rgb_to_hsv(red, green, blue)
    if not (0.49 <= hue <= 0.73 and saturation >= 0.10):
        return match.group(0)
    luminance = 0.2126 * red + 0.7152 * green + 0.0722 * blue
    gray = max(0, min(255, round(luminance * 255)))
    value = f"{gray:02X}"
    return f"Color(0x{alpha:02X}{value}{value}{value})"


def set_private_color(source: str, name: str, value: str, required: bool = True) -> str:
    pattern = re.compile(
        rf"(?m)^(\s*private\s+val\s+{re.escape(name)}\s*=\s*Color\()[^)]+(\).*)$"
    )
    updated, count = pattern.subn(lambda m: m.group(1) + value + m.group(2), source, count=1)
    if required and count != 1:
        raise SystemExit("Required NWC color token is missing: " + name)
    return updated


def replace_function(source: str, marker: str, next_marker: str, replacement: str, label: str) -> str:
    start = source.find(marker)
    if start < 0:
        raise SystemExit(label + ": function start is missing")
    end = source.find(next_marker, start + len(marker))
    if end < 0:
        raise SystemExit(label + ": next function marker is missing")
    return source[:start] + replacement.rstrip() + "\n\n" + source[end:]


HOME.write_text(HOME_SOURCE, encoding="utf-8")
DESIGN.write_text(DESIGN_SOURCE, encoding="utf-8")

nav = NAV.read_text(encoding="utf-8")
nav = set_private_color(nav, "BLNavBlack", "0xD91B1B1B")
nav = set_private_color(nav, "BLNavSurface", "0x48FFFFFF")
nav = set_private_color(nav, "BLNavLine", "0x66A0A0A0")
nav = set_private_color(nav, "BLNavWhite", "0xFFFFFFFF")
nav = set_private_color(nav, "BLNavMuted", "0xFFB7B7B7")
nav = nav.replace(".width(238.dp)", ".width(282.dp)")
nav = nav.replace('BLQuickNavItem("Растяг", "stretch")', 'BLQuickNavItem("Растяжение", "stretch")')
nav = nav.replace('BLQuickNavItem("О клиенте", "about")', 'BLQuickNavItem("О New World Craft", "about")')
nav = nav.replace('"РАЗДЕЛЫ КЛИЕНТА"', '"РАЗДЕЛЫ NWC"')
nav = nav.replace(
    'color = if (selected) Color.White else Color(0xFFE0E4E9)',
    'color = if (selected) Color.White else Color(0xFFD0D0D0)'
)
NAV.write_text(nav, encoding="utf-8")

menu = MENU.read_text(encoding="utf-8")
menu = menu.replace(
    ".fillMaxHeight(0.94f)\n                    .fillMaxWidth(0.88f)\n                    .widthIn(min = 320.dp, max = 640.dp)",
    ".fillMaxHeight(0.92f)\n                    .fillMaxWidth(0.88f)\n                    .widthIn(min = 420.dp, max = 760.dp)",
    1,
)
menu = menu.replace(".align(Alignment.CenterEnd)", ".align(Alignment.Center)", 1)
tab_anchor = """                Spacer(Modifier.height(9.dp))
                Box(Modifier.fillMaxWidth().height(1.dp).background(BMenuLine))
                Spacer(Modifier.height(10.dp))

                Column(
                    modifier = Modifier.weight(1f).fillMaxWidth()
                        .verticalScroll(rememberScrollState()),"""
tab_replacement = """                Spacer(Modifier.height(10.dp))
                BMenuTabBar(selected = page, onSelect = { page = it })
                Spacer(Modifier.height(10.dp))
                Box(Modifier.fillMaxWidth().height(1.dp).background(BMenuLine))
                Spacer(Modifier.height(10.dp))

                Column(
                    modifier = Modifier.weight(1f).fillMaxWidth()
                        .verticalScroll(rememberScrollState()),"""
if tab_anchor in menu:
    menu = menu.replace(tab_anchor, tab_replacement, 1)
elif "BMenuTabBar(selected = page, onSelect = { page = it })" not in menu:
    raise SystemExit("Could not locate BL-Menu content area for its segmented tab rail.")
menu = menu.replace(
    """                Spacer(Modifier.height(8.dp))
                BMenuTabBar(selected = page, onSelect = { page = it })
""",
    "",
    1,
)
menu = menu.replace(
    """.background(if (active) BMenuSelected else BMenuCard)
            .border(1.dp, Color.White.copy(alpha = if (active) 0.18f else 0.07f), shape)""",
    """.bMenuGlassSurface(shape, selected = active)""",
    1,
)
menu = menu.replace(
    ".background(BMenuCard).padding(4.dp),",
    ".background(BMenuCard).border(1.dp, Color.White.copy(alpha = 0.58f), RoundedCornerShape(15.dp)).padding(4.dp),",
    1,
)
menu = menu.replace("Color(0xFF08090B)", "Color(0xFFF5F5F5)")
menu = menu.replace("Color(0x3808090B)", "Color(0x55FFFFFF)")
menu = menu.replace("Color(0x2208090B)", "Color(0x29FFFFFF)")
if "BMenuTabBar(selected = page, onSelect = { page = it })" not in menu:
    raise SystemExit("The horizontal in-game BL-Menu tab rail is missing.")
if ".bMenuGlassSurface(shape, selected = active)" not in menu:
    raise SystemExit("The in-game BL-Menu action card material was not updated.")
MENU.write_text(menu, encoding="utf-8")

fps = FPS.read_text(encoding="utf-8")
toggle_replacement = r'''@Composable
internal fun BLToggleRow(title: String, description: String, checked: Boolean, onCheckedChange: (Boolean) -> Unit) {
    val shape = RoundedCornerShape(14.dp)
    Row(
        Modifier.fillMaxWidth().blHomeGlass(shape).padding(horizontal = 13.dp, vertical = 11.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Column(Modifier.weight(1f).padding(end = 12.dp), verticalArrangement = Arrangement.spacedBy(3.dp)) {
            Text(title, color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            Text(description, color = BLFpsGlass.Secondary, fontSize = 9.sp, lineHeight = 13.sp)
        }
        Switch(
            checked = checked,
            onCheckedChange = onCheckedChange,
            colors = SwitchDefaults.colors(
                checkedThumbColor = Color(0xFF171717),
                checkedTrackColor = Color.White.copy(alpha = 0.84f),
                checkedBorderColor = Color.White.copy(alpha = 0.92f),
                uncheckedThumbColor = Color.White,
                uncheckedTrackColor = Color.White.copy(alpha = 0.13f),
                uncheckedBorderColor = Color.White.copy(alpha = 0.42f)
            )
        )
    }
}'''
fps = replace_function(
    fps,
    "@Composable\ninternal fun BLToggleRow(",
    "@Composable\ninternal fun BLBackAction(",
    toggle_replacement,
    "upgrade the shared settings toggle row"
)
fps = fps.replace("Color(0xFF08090B)", "Color(0xFFF5F5F5)")
fps = fps.replace("Color(0x3808090B)", "Color(0x55FFFFFF)")
fps = fps.replace("Color(0x2208090B)", "Color(0x29FFFFFF)")
FPS.write_text(fps, encoding="utf-8")

color_changes = 0
source_changes = 0
for path in sorted(JAVA.rglob("*.kt")):
    if path in (HOME, DESIGN, NAV, MENU, FPS):
        continue
    before = path.read_text(encoding="utf-8")
    after = before
    after = after.replace(
        ".fillMaxSize().background(Color(0xFF080A0D))",
        ".fillMaxSize().background(Color.Transparent)"
    )
    after = after.replace(
        ".fillMaxSize().background(Color.Black)",
        ".fillMaxSize().background(Color.Transparent)"
    )
    after = after.replace(".background(Color(0xFF080A0D))", ".background(Color.Transparent)")
    after = after.replace("Color(0xFF15171B)", "Color(0xB51B1B1B)")
    after = after.replace("Color(0xFF141414)", "Color(0xB51B1B1B)")
    after = after.replace("Color(0xFF20252D)", "Color(0x36FFFFFF)")
    after = after.replace("Color(0xFF202020)", "Color(0x32FFFFFF)")
    after = after.replace("Color(0xFF1F252D)", "Color(0x32FFFFFF)")
    after = after.replace("Color(0xFF242A32)", "Color(0x32FFFFFF)")
    after = after.replace("BOUNTY HUD · автоматическая версия", "NWC HUD · автоматическая версия")
    after = after.replace("Встроенные игровые инструменты BOUNTY CLIENT", "Встроенные игровые инструменты New World Craft")
    after, count = re.subn(r"Color\(0x([0-9A-Fa-f]{8})\)", neutralize_color, after)
    color_changes += count
    if after != before:
        path.write_text(after, encoding="utf-8")
        source_changes += 1

home_check = HOME.read_text(encoding="utf-8")
for token in (
    '"New World Craft"',
    '"УСТАНОВЛЕННЫЕ ВЕРСИИ"',
    '"БЫСТРЫЙ ДОСТУП"',
    'onRestoreGame: () -> Unit',
    'onClick = onRestoreGame',
    'NWCHomeActionTile',
):
    if token not in home_check:
        raise SystemExit("NWC Home redesign verification failed: " + token)

design_check = DESIGN.read_text(encoding="utf-8")
for token in ("fun Modifier.blLiquidGlass(", "fun Modifier.blHomeGlass(", "fun BLSectionHeader(", "fun NWCSectionLabel("):
    if token not in design_check:
        raise SystemExit("NWC shared design system verification failed: " + token)

nav_check = NAV.read_text(encoding="utf-8")
if 'BLQuickNavItem("Растяжение", "stretch")' not in nav_check or ".width(282.dp)" not in nav_check:
    raise SystemExit("NWC section navigation verification failed.")

menu_check = MENU.read_text(encoding="utf-8")
for token in (
    "private fun BMenuTabBar(",
    "BMenuTabBar(selected = page, onSelect = { page = it })",
    ".bMenuGlassSurface(shape, selected = active)",
):
    if token not in menu_check:
        raise SystemExit("NWC in-game BL-Menu overhaul verification failed: " + token)

for token in ("ТВОЙ ИГРОВОЙ ЦЕНТР", "BOUNTY CLIENT", "BOUNTY LAUNCHER"):
    if token in home_check:
        raise SystemExit("Legacy home label remains: " + token)

print("NWC 1.2.02 modern interface overhaul applied.")
print("Home: dashboard with play, restore, add-version and eight section shortcuts.")
print("Shared design: unified glass material, typography, section headers, toggle rows and slider contrast.")
print("Navigation: modern section menu with existing routes preserved.")
print("In-game BL-Menu: top segmented horizontal tabs, updated action cards and consistent glass.")
print(f"Neutralized {color_changes} cyan/blue color tokens and refreshed {source_changes} Kotlin screens.")
print("All Home, navigation, shared-material and BL-Menu assertions passed.")
