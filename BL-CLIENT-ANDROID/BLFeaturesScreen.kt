package com.israadev.nuxlauncher.ui.screens

import android.content.Context
import android.graphics.Typeface
import android.os.Build
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.ArrowBack
import androidx.compose.material.icons.outlined.CameraAlt
import androidx.compose.material.icons.outlined.Keyboard
import androidx.compose.material.icons.outlined.Memory
import androidx.compose.material.icons.outlined.Mouse
import androidx.compose.material.icons.outlined.NetworkCheck
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.LocalTextStyle
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.core.settings.BLFeaturePrefs
import com.israadev.nuxlauncher.core.settings.BLFeatureSettings
import java.io.File

private object BLFeatureColors {
    val Background = Color(0xFF050505)
    val Card = Color(0xFF141414)
    val Nested = Color(0xFF292929)
    val Border = Color(0xFFBDBDBD)
    val Primary = Color(0xFFFFFFFF)
    val Secondary = Color(0xFFBDBDBD)
    val Button = Color(0xFFFFFFFF)
    val ButtonText = Color(0xFF050505)
}

@Composable
fun BLFeaturesScreen(
    onNavigateBack: () -> Unit,
    modifier: Modifier = Modifier
) {
    val context = LocalContext.current
    LaunchedEffect(context) { BLFeaturePrefs.load(context) }
    val config by BLFeaturePrefs.settings.collectAsState()
    val font = remember(context) {
        runCatching { FontFamily(Typeface.createFromAsset(context.assets, "fonts/Baloo2.ttf")) }
            .getOrElse { FontFamily.Default }
    }

    CompositionLocalProvider(LocalTextStyle provides LocalTextStyle.current.copy(fontFamily = font)) {
        Column(
            modifier = modifier.fillMaxSize().background(BLFeatureColors.Background)
                .verticalScroll(rememberScrollState()).padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Text("BL-Features", color = BLFeatureColors.Primary, fontSize = 23.sp, fontWeight = FontWeight.ExtraBold)
                    Text("Встроенные игровые инструменты BOUNTY CLIENT", color = BLFeatureColors.Secondary, fontSize = 11.sp)
                }
                Spacer(Modifier.size(2.dp))
            }

            FeatureSectionHeader("ИГРОВЫЕ ФУНКЦИИ", "Включай нужные инструменты. Состояние синхронизируется с BL-Menu.")
            FeatureToggleCard(
                title = "CPS Counter",
                description = "Счётчик кликов левой и правой кнопки физической мыши.",
                icon = Icons.Outlined.Mouse,
                checked = config.cpsCounterEnabled,
                onCheckedChange = { enabled -> BLFeaturePrefs.update(context) { it.copy(cpsCounterEnabled = enabled) } }
            )
            FeatureToggleCard(
                title = "Network HUD",
                description = "Сетевой индикатор и телеметрия соединения. Ping появится при подключении игрового источника данных.",
                icon = Icons.Outlined.NetworkCheck,
                checked = config.networkHudEnabled,
                onCheckedChange = { enabled -> BLFeaturePrefs.update(context) { it.copy(networkHudEnabled = enabled) } }
            )
            FeatureToggleCard(
                title = "Photo Mode",
                description = "Режим скриншотов: скрывает информационные индикаторы BL-Features. HUD Minecraft и экранные кнопки пока не меняет.",
                icon = Icons.Outlined.CameraAlt,
                checked = config.photoModeEnabled,
                onCheckedChange = { enabled -> BLFeaturePrefs.update(context) { it.copy(photoModeEnabled = enabled) } }
            )
            FeatureToggleCard(
                title = "Keystrokes HUD",
                description = "Показывает WASD, Space, Shift и Ctrl при нажатии на физической клавиатуре.",
                icon = Icons.Outlined.Keyboard,
                checked = config.keystrokesHudEnabled,
                onCheckedChange = { enabled -> BLFeaturePrefs.update(context) { it.copy(keystrokesHudEnabled = enabled) } }
            )

            FeatureSectionHeader("HUD & CONTROLS", "Настройка положения и внешнего вида игровых индикаторов.")
            HudEditorCard(config = config, context = context)

            FeatureSectionHeader("PERFORMANCE MONITOR", "Датчики устройства и ограничения Android.")
            PerformanceAccessCard(context)

            FeatureSectionHeader("СИНХРОНИЗАЦИЯ", "Изменения сохраняются в одном профиле BL-Features и доступны из лаунчера и игрового меню.")
            GlassCard {
                Text("Настройки сохраняются на устройстве и не зависят от выбранной версии Minecraft. Само отображение телеметрии зависит от доступных игровых и системных данных.", color = BLFeatureColors.Secondary, fontSize = 11.sp, lineHeight = 16.sp)
            }
        }
    }
}

@Composable
private fun FeatureSectionHeader(title: String, subtitle: String) {
    Column(verticalArrangement = Arrangement.spacedBy(3.dp)) {
        Text(title, color = BLFeatureColors.Secondary, fontSize = 10.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.sp)
        Text(subtitle, color = BLFeatureColors.Secondary.copy(alpha = 0.85f), fontSize = 10.sp, lineHeight = 14.sp)
    }
}

@Composable
private fun GlassCard(content: @Composable ColumnScope.() -> Unit) {
    val shape = RoundedCornerShape(16.dp)
    Column(
        modifier = Modifier.fillMaxWidth().clip(shape)
            .background(BLFeatureColors.Card)
            .border(1.dp, BLFeatureColors.Border.copy(alpha = 0.22f), shape)
            .padding(13.dp),
        verticalArrangement = Arrangement.spacedBy(9.dp),
        content = content
    )
}

@Composable
private fun FeatureToggleCard(
    title: String,
    description: String,
    icon: ImageVector,
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit
) {
    GlassCard {
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Box(
                Modifier.size(38.dp).clip(RoundedCornerShape(11.dp))
                    .background(BLFeatureColors.Nested)
                    .border(1.dp, BLFeatureColors.Border.copy(alpha = 0.14f), RoundedCornerShape(11.dp)),
                contentAlignment = Alignment.Center
            ) {
                androidx.compose.material3.Icon(icon, contentDescription = null, tint = BLFeatureColors.Primary, modifier = Modifier.size(19.dp))
            }
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text(title, color = BLFeatureColors.Primary, fontSize = 14.sp, fontWeight = FontWeight.Bold)
                Text(description, color = BLFeatureColors.Secondary, fontSize = 10.sp, lineHeight = 14.sp)
            }
            Switch(
                checked = checked,
                onCheckedChange = onCheckedChange,
                colors = SwitchDefaults.colors(
                    checkedThumbColor = BLFeatureColors.ButtonText,
                    checkedTrackColor = BLFeatureColors.Button,
                    uncheckedThumbColor = BLFeatureColors.Secondary,
                    uncheckedTrackColor = BLFeatureColors.Nested,
                    uncheckedBorderColor = BLFeatureColors.Border.copy(alpha = 0.3f)
                )
            )
        }
    }
}

@Composable
private fun HudEditorCard(config: BLFeatureSettings, context: Context) {
    var cpsX by remember(config.cpsXPercent) { mutableIntStateOf(config.cpsXPercent) }
    var cpsY by remember(config.cpsYPercent) { mutableIntStateOf(config.cpsYPercent) }
    var keysX by remember(config.keysXPercent) { mutableIntStateOf(config.keysXPercent) }
    var keysY by remember(config.keysYPercent) { mutableIntStateOf(config.keysYPercent) }
    var networkX by remember(config.networkXPercent) { mutableIntStateOf(config.networkXPercent) }
    var networkY by remember(config.networkYPercent) { mutableIntStateOf(config.networkYPercent) }
    var scale by remember(config.hudScalePercent) { mutableIntStateOf(config.hudScalePercent) }
    var opacity by remember(config.hudOpacityPercent) { mutableIntStateOf(config.hudOpacityPercent) }

    GlassCard {
        Text("Предпросмотр", color = BLFeatureColors.Primary, fontSize = 12.sp, fontWeight = FontWeight.Bold)
        BoxWithConstraints(
            Modifier.fillMaxWidth().height(132.dp).clip(RoundedCornerShape(12.dp))
                .background(Color(0xFF080808))
                .border(1.dp, BLFeatureColors.Border.copy(alpha = 0.18f), RoundedCornerShape(12.dp))
        ) {
            val previewScale = scale / 100f
            val previewAlpha = opacity / 100f
            Box(Modifier.offset(
                x = (maxWidth * (cpsX / 100f)).coerceAtMost((maxWidth - 80.dp).coerceAtLeast(0.dp)),
                y = (maxHeight * (cpsY / 100f)).coerceAtMost((maxHeight - 22.dp).coerceAtLeast(0.dp))
            ).graphicsLayer { scaleX = previewScale; scaleY = previewScale; alpha = previewAlpha }
                .background(BLFeatureColors.Nested, RoundedCornerShape(7.dp)).padding(6.dp)) {
                Text("CPS  8 | 6", color = Color.White, fontSize = 9.sp)
            }
            Box(Modifier.offset(
                x = (maxWidth * (keysX / 100f)).coerceAtMost((maxWidth - 128.dp).coerceAtLeast(0.dp)),
                y = (maxHeight * (keysY / 100f)).coerceAtMost((maxHeight - 35.dp).coerceAtLeast(0.dp))
            ).graphicsLayer { scaleX = previewScale; scaleY = previewScale; alpha = previewAlpha }
                .background(BLFeatureColors.Nested, RoundedCornerShape(7.dp)).padding(6.dp)) {
                Text("W  A  S  D\nSPACE  SHIFT  CTRL", color = Color.White, fontSize = 8.sp, lineHeight = 10.sp)
            }
            Box(Modifier.offset(
                x = (maxWidth * (networkX / 100f)).coerceAtMost((maxWidth - 98.dp).coerceAtLeast(0.dp)),
                y = (maxHeight * (networkY / 100f)).coerceAtMost((maxHeight - 22.dp).coerceAtLeast(0.dp))
            ).graphicsLayer { scaleX = previewScale; scaleY = previewScale; alpha = previewAlpha }
                .background(BLFeatureColors.Nested, RoundedCornerShape(7.dp)).padding(6.dp)) {
                Text("NETWORK  PING —", color = Color.White, fontSize = 8.sp)
            }
        }

        Text("CPS COUNTER", color = BLFeatureColors.Primary, fontSize = 10.sp, fontWeight = FontWeight.Bold)
        HudSlider("По горизонтали", cpsX, 0..90) { cpsX = it }
        HudSlider("По вертикали", cpsY, 0..90) { cpsY = it }

        Text("KEYSTROKES HUD", color = BLFeatureColors.Primary, fontSize = 10.sp, fontWeight = FontWeight.Bold)
        HudSlider("По горизонтали", keysX, 0..90) { keysX = it }
        HudSlider("По вертикали", keysY, 0..90) { keysY = it }

        Text("NETWORK HUD", color = BLFeatureColors.Primary, fontSize = 10.sp, fontWeight = FontWeight.Bold)
        HudSlider("По горизонтали", networkX, 0..90) { networkX = it }
        HudSlider("По вертикали", networkY, 0..90) { networkY = it }

        HudSlider("Размер всех элементов", scale, 60..160) { scale = it }
        HudSlider("Прозрачность всех элементов", opacity, 25..100) { opacity = it }
        Button(
            onClick = {
                BLFeaturePrefs.update(context) {
                    it.copy(
                        cpsXPercent = cpsX, cpsYPercent = cpsY,
                        keysXPercent = keysX, keysYPercent = keysY,
                        networkXPercent = networkX, networkYPercent = networkY,
                        hudScalePercent = scale, hudOpacityPercent = opacity
                    )
                }
            },
            modifier = Modifier.fillMaxWidth(),
            colors = ButtonDefaults.buttonColors(containerColor = BLFeatureColors.Button, contentColor = BLFeatureColors.ButtonText),
            shape = RoundedCornerShape(11.dp)
        ) {
            Text("Сохранить расположение HUD", fontSize = 11.sp, fontWeight = FontWeight.Bold)
        }
    }
}

@Composable
private fun HudSlider(title: String, value: Int, range: IntRange, onChange: (Int) -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Text(title, color = BLFeatureColors.Secondary, fontSize = 10.sp, modifier = Modifier.weight(1f))
            Text("$value", color = BLFeatureColors.Primary, fontSize = 10.sp, fontWeight = FontWeight.Bold)
        }
        Slider(
            value = value.toFloat(),
            onValueChange = { onChange(it.toInt()) },
            valueRange = range.first.toFloat()..range.last.toFloat(),
            colors = SliderDefaults.colors(
                thumbColor = BLFeatureColors.Primary,
                activeTrackColor = BLFeatureColors.Primary,
                inactiveTrackColor = BLFeatureColors.Border.copy(alpha = 0.28f)
            )
        )
    }
}

private data class BLAccessItem(
    val title: String,
    val detail: String,
    val available: Boolean
)

@Composable
private fun PerformanceAccessCard(context: Context) {
    val items = remember(context) { probeBLAccess(context) }
    GlassCard {
        Row(verticalAlignment = Alignment.CenterVertically) {
            androidx.compose.material3.Icon(Icons.Outlined.Memory, contentDescription = null, tint = BLFeatureColors.Primary, modifier = Modifier.size(18.dp))
            Text("ДОСТУП К ДАННЫМ УСТРОЙСТВА", color = BLFeatureColors.Primary, fontSize = 11.sp, fontWeight = FontWeight.Bold)
        }
        items.forEach { item ->
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Text(item.title, color = BLFeatureColors.Primary, fontSize = 11.sp, fontWeight = FontWeight.SemiBold)
                    Text(item.detail, color = BLFeatureColors.Secondary, fontSize = 9.sp, lineHeight = 12.sp)
                }
                Text(if (item.available) "ДОСТУПНО" else "ОГРАНИЧЕНО", color = if (item.available) BLFeatureColors.Primary else BLFeatureColors.Secondary, fontSize = 8.sp, fontWeight = FontWeight.Bold)
            }
        }
        Text(
            "Для базовой загрузки CPU, RAM и системного thermal-status отдельное разрешение Android не требуется. Если ядро или производитель блокирует датчик в /proc или /sys, кнопка «Разрешить» не сможет открыть его — такой показатель будет отмечен как недоступный.",
            color = BLFeatureColors.Secondary, fontSize = 9.sp, lineHeight = 13.sp
        )
    }
}

private fun probeBLAccess(context: Context): List<BLAccessItem> {
    fun readable(path: String) = runCatching { File(path).canRead() && File(path).readText().isNotBlank() }.getOrDefault(false)
    val cpu = readable("/proc/stat")
    val ram = readable("/proc/meminfo")
    val frequency = runCatching {
        File("/sys/devices/system/cpu").listFiles().orEmpty()
            .filter { it.name.matches(Regex("cpu[0-9]+")) }
            .any { File(it, "cpufreq/scaling_cur_freq").let { f -> f.canRead() && f.readText().trim().isNotEmpty() } }
    }.getOrDefault(false)
    val thermal = runCatching {
        File("/sys/class/thermal").listFiles().orEmpty()
            .any { it.name.startsWith("thermal_zone") && File(it, "temp").canRead() }
    }.getOrDefault(false)
    val gpu = runCatching {
        File("/sys/class/kgsl/kgsl-3d0/gpubusy").canRead() ||
            File("/sys/class/devfreq").listFiles().orEmpty().any { File(it, "load").canRead() || File(it, "cur_freq").canRead() }
    }.getOrDefault(false)
    @Suppress("UNUSED_VARIABLE")
    val api = Build.VERSION.SDK_INT
    return listOf(
        BLAccessItem("CPU: общая и покорная нагрузка", if (cpu) "Читается из системного счётчика /proc/stat." else "Android или ядро не предоставили счётчик.", cpu),
        BLAccessItem("Частота CPU", if (frequency) "Найдена доступная частота одного или нескольких ядер." else "Частоты закрыты прошивкой или не опубликованы.", frequency),
        BLAccessItem("Оперативная память", if (ram) "Объём и доступная RAM читаются из /proc/meminfo." else "Системная информация о памяти недоступна.", ram),
        BLAccessItem("Температурные датчики", if (thermal) "Обнаружен хотя бы один системный thermal-zone." else "Датчики закрыты или не экспортируются приложению.", thermal),
        BLAccessItem("GPU: нагрузка и частота", if (gpu) "Найден интерфейс KGSL или Devfreq; значения проверяются отдельно." else "Производитель не открыл стандартный интерфейс GPU.", gpu)
    )
}
