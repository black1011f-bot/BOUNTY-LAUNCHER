package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Slider
import androidx.compose.material3.Switch
import android.app.ActivityManager
import kotlin.math.roundToInt
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.core.settings.SettingsManager

@Composable
fun BLFpsSettingsScreen(onNavigateBack: () -> Unit, modifier: Modifier = Modifier) {
    val context = LocalContext.current
    val settings by SettingsManager.settings.collectAsState()
    val cardShape = RoundedCornerShape(15.dp)

    fun update(next: com.israadev.nuxlauncher.core.models.LauncherSettings) {
        SettingsManager.updateSettings(context, next)
    }

    Column(
        modifier.fillMaxSize().background(Color(0xFF080A0D))
            .verticalScroll(rememberScrollState()).padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("ПРОИЗВОДИТЕЛЬНОСТЬ", color = Color.White, fontWeight = FontWeight.ExtraBold, fontSize = 19.sp)
                Text("FPS, нагрузка и режим работы Minecraft", color = Color(0xFFADB6C1), fontSize = 11.sp)
            }
            BLBackAction(onNavigateBack)
        }

        val maxRamMb = remember(context) {
            val info = ActivityManager.MemoryInfo()
            (context.getSystemService(android.content.Context.ACTIVITY_SERVICE) as ActivityManager).getMemoryInfo(info)
            ((info.totalMem / (1024L * 1024L)) * 0.62f).toInt().coerceIn(1024, 6144)
        }

        Column(Modifier.fillMaxWidth().blLiquidGlass(cardShape).padding(13.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("ПАМЯТЬ И РАЗРЕШЕНИЕ", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 13.sp)
            Text("Память Minecraft: ${settings.ramMb} МБ", color = Color.White, fontSize = 11.sp)
            Slider(
                value = settings.ramMb.toFloat().coerceIn(512f, maxRamMb.toFloat()),
                onValueChange = { update(settings.copy(ramMb = it.roundToInt().coerceIn(512, maxRamMb))) },
                valueRange = 512f..maxRamMb.toFloat()
            )
            Text("Больше памяти не всегда означает больше FPS. Оставляй запас для Android.", color = Color(0xFFADB6C1), fontSize = 10.sp)
            BLThinDivider()
            Text("Масштаб рендера: ${settings.resolutionRatio}%", color = Color.White, fontSize = 11.sp)
            Slider(
                value = settings.resolutionRatio.toFloat().coerceIn(40f, 125f),
                onValueChange = { update(settings.copy(resolutionRatio = it.roundToInt().coerceIn(40, 125))) },
                valueRange = 40f..125f
            )
            Text("Уменьшение масштаба может повысить FPS, но сделает изображение менее чётким.", color = Color(0xFFADB6C1), fontSize = 10.sp)
        }

        Column(Modifier.fillMaxWidth().blLiquidGlass(cardShape).padding(13.dp),
            verticalArrangement = Arrangement.spacedBy(11.dp)) {
            BLToggleRow(
                "Счётчик FPS",
                "Показывать частоту кадров поверх игры.",
                settings.showFpsHud
            ) { update(settings.copy(showFpsHud = it)) }
            BLThinDivider()
            BLToggleRow(
                "Автооптимизация Minecraft",
                "Автоматически отключать тяжёлые эффекты, если это помогает производительности.",
                settings.autoOptimizeMinecraft
            ) { update(settings.copy(autoOptimizeMinecraft = it)) }
            BLThinDivider()
            BLToggleRow(
                "Стабильная производительность",
                "Удерживать более ровную нагрузку во время игры.",
                settings.sustainedPerformanceMode
            ) { update(settings.copy(sustainedPerformanceMode = it)) }
            BLThinDivider()
            BLToggleRow(
                "Ограничить экран до 60 Гц",
                "Может уменьшить нагрев и расход батареи на экранах с высокой частотой.",
                settings.lockRefresh60
            ) { update(settings.copy(lockRefresh60 = it)) }
            BLThinDivider()
            BLToggleRow(
                "Энергосбережение",
                "Включить профиль с меньшей нагрузкой и расходом энергии.",
                settings.powerSaverMode
            ) { update(settings.copy(powerSaverMode = it)) }
        }

        Text(
            "Фактический FPS зависит от версии Minecraft, графического драйвера, мира и температуры устройства.",
            color = Color(0xFF89929E), fontSize = 10.sp, lineHeight = 14.sp
        )
    }
}

@Composable
internal fun BLToggleRow(
    title: String,
    description: String,
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit
) {
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f).padding(end = 10.dp), verticalArrangement = Arrangement.spacedBy(3.dp)) {
            Text(title, color = Color.White, fontWeight = FontWeight.SemiBold, fontSize = 13.sp)
            Text(description, color = Color(0xFFADB6C1), fontSize = 10.sp, lineHeight = 14.sp)
        }
        Switch(checked = checked, onCheckedChange = onCheckedChange)
    }
}

@Composable
internal fun BLBackAction(onClick: () -> Unit) {
    Box(
        Modifier.clip(RoundedCornerShape(10.dp)).blLiquidGlass(RoundedCornerShape(10.dp), selected = true)
            .clickable(onClick = onClick)
            .padding(horizontal = 15.dp, vertical = 9.dp)
    ) {
        Text("Назад", color = Color.White, fontSize = 11.sp, fontWeight = FontWeight.Bold)
    }
}

@Composable
internal fun BLThinDivider() {
    Box(Modifier.fillMaxWidth().height(1.dp).background(Color.White.copy(alpha = 0.10f)))
}
