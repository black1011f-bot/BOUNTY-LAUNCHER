package com.israadev.nuxlauncher.ui.screens

import androidx.compose.runtime.mutableStateOf

import kotlinx.coroutines.withContext

import kotlinx.coroutines.Dispatchers

import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.draw.drawBehind
import androidx.compose.animation.core.tween
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.LinearEasing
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
    val Background = Color.Transparent
    val Card = Color.White.copy(alpha = 0.10f)
    val Nested = Color.White.copy(alpha = 0.075f)
    val Border = Color.White.copy(alpha = 0.42f)
    val Primary = Color.White
    val Secondary = Color.White.copy(alpha = 0.76f)
    val Button = Color.White.copy(alpha = 0.17f)
    val ButtonText = Color.White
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
        Box(modifier = modifier.fillMaxSize()) {
            Column(
                modifier = Modifier.fillMaxSize()
                    .verticalScroll(rememberScrollState()).padding(16.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
            GlassCard {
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
                description = "Показывает TCP RTT до сервера после подключения. Это задержка сетевого соединения, а не внутриигровой KeepAlive ping.",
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

            FeatureSectionHeader("HUD И УПРАВЛЕНИЕ", "Настройка положения и внешнего вида игровых индикаторов.")
            HudEditorCard(config = config, context = context)

            FeatureSectionHeader("МОНИТОРИНГ ПРОИЗВОДИТЕЛЬНОСТИ", "Датчики устройства и ограничения Android.")
            PerformanceAccessCard(context)

            FeatureSectionHeader("СИНХРОНИЗАЦИЯ", "Изменения сохраняются в одном профиле BL-Features и доступны из лаунчера и игрового меню.")
            GlassCard {
                Text("Настройки сохраняются на устройстве и не зависят от выбранной версии Minecraft. Само отображение телеметрии зависит от доступных игровых и системных данных.", color = BLFeatureColors.Secondary, fontSize = 11.sp, lineHeight = 16.sp)
            }
            }
        }
    }
}

@Composable
private fun FeatureSectionHeader(title: String, subtitle: String) {
    val shape = RoundedCornerShape(12.dp)
    Column(
        modifier = Modifier.fillMaxWidth()
            .blHomeGlass(shape)
            .padding(horizontal = 12.dp, vertical = 10.dp),
        verticalArrangement = Arrangement.spacedBy(3.dp)
    ) {
        Text(title, color = BLFeatureColors.Primary, fontSize = 10.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.8.sp)
        Text(subtitle, color = BLFeatureColors.Secondary, fontSize = 10.sp, lineHeight = 14.sp)
    }
}

@Composable
private fun GlassCard(content: @Composable ColumnScope.() -> Unit) {
    val shape = RoundedCornerShape(17.dp)
    Column(
        modifier = Modifier.fillMaxWidth()
            .blHomeGlass(shape)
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
            val iconShape = RoundedCornerShape(11.dp)
            Box(
                Modifier.size(38.dp).blHomeGlass(iconShape),
                contentAlignment = Alignment.Center
            ) {
                androidx.compose.material3.Icon(icon, contentDescription = null, tint = Color.White, modifier = Modifier.size(19.dp))
            }
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text(title, color = BLFeatureColors.Primary, fontSize = 14.sp, fontWeight = FontWeight.Bold)
                Text(description, color = BLFeatureColors.Secondary, fontSize = 10.sp, lineHeight = 14.sp)
            }
            Switch(
                checked = checked,
                onCheckedChange = onCheckedChange,
                colors = SwitchDefaults.colors(
                    checkedThumbColor = Color.White,
                    checkedTrackColor = Color.White.copy(alpha = 0.42f),
                    checkedBorderColor = Color.White.copy(alpha = 0.76f),
                    uncheckedThumbColor = Color.White.copy(alpha = 0.92f),
                    uncheckedTrackColor = Color.White.copy(alpha = 0.14f),
                    uncheckedBorderColor = Color.White.copy(alpha = 0.36f)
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
        val previewShape = RoundedCornerShape(12.dp)
        BoxWithConstraints(
            Modifier.fillMaxWidth().height(132.dp).blHomeGlass(previewShape)
        ) {
            val previewScale = scale / 100f
            val previewAlpha = opacity / 100f
            Box(Modifier.offset(
                x = (maxWidth * (cpsX / 100f)).coerceAtMost((maxWidth - 80.dp).coerceAtLeast(0.dp)),
                y = (maxHeight * (cpsY / 100f)).coerceAtMost((maxHeight - 22.dp).coerceAtLeast(0.dp))
            ).graphicsLayer { scaleX = previewScale; scaleY = previewScale; alpha = previewAlpha }
                .blHomeGlass(RoundedCornerShape(7.dp), selected = true).padding(6.dp)) {
                Text("CPS  8 | 6", color = Color.White, fontSize = 9.sp)
            }
            Box(Modifier.offset(
                x = (maxWidth * (keysX / 100f)).coerceAtMost((maxWidth - 128.dp).coerceAtLeast(0.dp)),
                y = (maxHeight * (keysY / 100f)).coerceAtMost((maxHeight - 35.dp).coerceAtLeast(0.dp))
            ).graphicsLayer { scaleX = previewScale; scaleY = previewScale; alpha = previewAlpha }
                .blHomeGlass(RoundedCornerShape(7.dp)).padding(6.dp)) {
                Text("W  A  S  D\nSPACE  SHIFT  CTRL", color = Color.White, fontSize = 8.sp, lineHeight = 10.sp)
            }
            Box(Modifier.offset(
                x = (maxWidth * (networkX / 100f)).coerceAtMost((maxWidth - 98.dp).coerceAtLeast(0.dp)),
                y = (maxHeight * (networkY / 100f)).coerceAtMost((maxHeight - 22.dp).coerceAtLeast(0.dp))
            ).graphicsLayer { scaleX = previewScale; scaleY = previewScale; alpha = previewAlpha }
                .blHomeGlass(RoundedCornerShape(7.dp)).padding(6.dp)) {
                Text("NETWORK  RTT —", color = Color.White, fontSize = 8.sp)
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
            modifier = Modifier.fillMaxWidth()
                .blHomeGlass(RoundedCornerShape(11.dp), selected = true),
            colors = ButtonDefaults.buttonColors(containerColor = Color.Transparent, contentColor = Color.White),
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
                thumbColor = Color.White,
                activeTrackColor = Color.White,
                inactiveTrackColor = Color.White.copy(alpha = 0.28f)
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
    var items by remember(context) { mutableStateOf<List<BLAccessItem>?>(null) }
    LaunchedEffect(context) {
        items = withContext(Dispatchers.IO) { probeBLAccess(context) }
    }
    GlassCard {
        Row(verticalAlignment = Alignment.CenterVertically) {
            androidx.compose.material3.Icon(Icons.Outlined.Memory, contentDescription = null, tint = BLFeatureColors.Primary, modifier = Modifier.size(18.dp))
            Text("ДОСТУП К ДАННЫМ УСТРОЙСТВА", color = BLFeatureColors.Primary, fontSize = 11.sp, fontWeight = FontWeight.Bold)
        }
        val checkedItems = items
        if (checkedItems == null) {
            Text("Проверка доступности системных датчиков…", color = BLFeatureColors.Secondary, fontSize = 10.sp)
        } else {
            checkedItems.forEach { item ->
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                        Text(item.title, color = BLFeatureColors.Primary, fontSize = 11.sp, fontWeight = FontWeight.SemiBold)
                        Text(item.detail, color = BLFeatureColors.Secondary, fontSize = 9.sp, lineHeight = 12.sp)
                    }
                    Text(if (item.available) "ДОСТУПНО" else "ОГРАНИЧЕНО", color = BLFeatureColors.Primary, fontSize = 8.sp, fontWeight = FontWeight.Bold)
                }
            }
        }
        Text(
            "Отдельное разрешение Android для CPU, RAM и базового thermal-status не требуется. Доступность частот и GPU-датчиков зависит от прошивки и ядра устройства.",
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
    return listOf(
        BLAccessItem("CPU: загрузка процессора", if (cpu) "Читается из системного счётчика /proc/stat." else "Android или ядро не предоставили счётчик.", cpu),
        BLAccessItem("Частота CPU", if (frequency) "Найдена доступная частота одного или нескольких ядер." else "Частоты закрыты прошивкой или не опубликованы.", frequency),
        BLAccessItem("Оперативная память", if (ram) "Объём и доступная RAM читаются из /proc/meminfo." else "Системная информация о памяти недоступна.", ram),
        BLAccessItem("Температурные датчики", if (thermal) "Обнаружен хотя бы один системный thermal-zone." else "Датчики закрыты или не экспортируются приложению.", thermal),
        BLAccessItem("GPU: нагрузка и частота", if (gpu) "Найден интерфейс KGSL или Devfreq; значения проверяются отдельно." else "Производитель не открыл стандартный интерфейс GPU.", gpu)
    )
}
