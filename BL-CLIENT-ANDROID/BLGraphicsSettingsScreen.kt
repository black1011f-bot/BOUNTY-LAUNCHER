package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Slider
import androidx.compose.material3.Switch
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.roundToInt
import com.israadev.nuxlauncher.core.settings.BLGraphicsConfig
import com.israadev.nuxlauncher.core.settings.BLGraphicsPrefs

@Composable
fun BLGraphicsSettingsScreen(onNavigateBack: () -> Unit, modifier: Modifier = Modifier) {
    val context = LocalContext.current
    var config by remember(context) { mutableStateOf(BLGraphicsPrefs.load(context)) }
    val sharedGraphicsConfig by BLGraphicsPrefs.changes.collectAsState()
    LaunchedEffect(sharedGraphicsConfig) {
        sharedGraphicsConfig?.let { shared ->
            if (shared != config) config = shared
        }
    }

    fun update(next: BLGraphicsConfig) {
        val safe = next.copy(preset = "custom")
        config = safe
        BLGraphicsPrefs.save(context, safe)
    }

    fun choosePreset(id: String) {
        val next = BLGraphicsPrefs.profile(context, id)
        config = next
        BLGraphicsPrefs.save(context, next)
    }

    Column(
        modifier.fillMaxSize()
            .background(Color(0xFF080A0D))
            .verticalScroll(rememberScrollState())
            .padding(start = 16.dp, end = 16.dp, top = 14.dp, bottom = 22.dp),
        verticalArrangement = Arrangement.spacedBy(11.dp)
    ) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                Text("ГРАФИКА", color = Color.White, fontWeight = FontWeight.ExtraBold, fontSize = 21.sp)
                Text(
                    "Качество изображения и дальность мира",
                    color = Color(0xFFADB6C1), fontSize = 11.sp
                )
            }
            BLBackAction(onNavigateBack)
        }

        Column(
            Modifier.fillMaxWidth().blLiquidGlass(RoundedCornerShape(16.dp)).padding(13.dp),
            verticalArrangement = Arrangement.spacedBy(9.dp)
        ) {
            Text("ПРОФИЛИ ГРАФИКИ", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            Row(
                Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(7.dp)
            ) {
                BLGraphicsChip("Авто", config.preset == "auto") { choosePreset("auto") }
                BLGraphicsChip("Производительность", config.preset == "performance") { choosePreset("performance") }
                BLGraphicsChip("Баланс", config.preset == "balanced") { choosePreset("balanced") }
                BLGraphicsChip("Качество", config.preset == "quality") { choosePreset("quality") }
            }
            Text(
                when (config.preset) {
                    "auto" -> "Профиль подобран по объёму оперативной памяти устройства."
                    "performance" -> "Минимум тяжёлых эффектов и короткая дальность для более ровного FPS."
                    "balanced" -> "Средние настройки для баланса чёткости и производительности."
                    "quality" -> "Больше деталей и дальность обзора. Нагрузка на устройство выше."
                    else -> "Пользовательские параметры. Измени их под свою сборку и версию Minecraft."
                },
                color = Color(0xFFADB6C1), fontSize = 10.sp, lineHeight = 14.sp
            )
        }

        Column(
            Modifier.fillMaxWidth().blLiquidGlass(RoundedCornerShape(16.dp)).padding(13.dp),
            verticalArrangement = Arrangement.spacedBy(7.dp)
        ) {
            Text("ДАЛЬНОСТЬ МИРА", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            Text(
                "Прорисовка: ${config.renderDistance} чанков",
                color = Color.White, fontSize = 11.sp, fontWeight = FontWeight.SemiBold
            )
            Slider(
                value = config.renderDistance.toFloat(),
                onValueChange = { update(config.copy(renderDistance = it.roundToInt().coerceIn(2, 32))) },
                valueRange = 2f..32f,
                steps = 29
            )
            Text(
                "Сколько чанков видно вокруг игрока. Большое значение сильнее нагружает процессор и видеоядро.",
                color = Color(0xFFADB6C1), fontSize = 10.sp, lineHeight = 14.sp
            )
            BLThinDivider()
            Text(
                "Симуляция: ${config.simulationDistance} чанков",
                color = Color.White, fontSize = 11.sp, fontWeight = FontWeight.SemiBold
            )
            Slider(
                value = config.simulationDistance.toFloat(),
                onValueChange = { update(config.copy(simulationDistance = it.roundToInt().coerceIn(5, 32))) },
                valueRange = 5f..32f,
                steps = 26
            )
            Text(
                "Дальность работы мобов, механизмов и обновления мира. Доступна в Minecraft Java 1.18 и новее.",
                color = Color(0xFFADB6C1), fontSize = 10.sp, lineHeight = 14.sp
            )
        }

        Column(
            Modifier.fillMaxWidth().blLiquidGlass(RoundedCornerShape(16.dp)).padding(13.dp),
            verticalArrangement = Arrangement.spacedBy(9.dp)
        ) {
            Text("КАЧЕСТВО ИЗОБРАЖЕНИЯ", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            Text("Графика", color = Color(0xFFADB6C1), fontSize = 10.sp)
            Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                BLGraphicsChip("Быстрая", config.graphicsPreset == "fast") {
                    update(config.copy(graphicsPreset = "fast"))
                }
                BLGraphicsChip("Детальная", config.graphicsPreset == "fancy") {
                    update(config.copy(graphicsPreset = "fancy"))
                }
            }
            BLThinDivider()
            Text("Облака", color = Color(0xFFADB6C1), fontSize = 10.sp)
            Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                BLGraphicsChip("Выкл.", config.clouds == "off") { update(config.copy(clouds = "off")) }
                BLGraphicsChip("Быстрые", config.clouds == "fast") { update(config.copy(clouds = "fast")) }
                BLGraphicsChip("Детальные", config.clouds == "fancy") { update(config.copy(clouds = "fancy")) }
            }
            BLThinDivider()
            Text("Частицы", color = Color(0xFFADB6C1), fontSize = 10.sp)
            Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                BLGraphicsChip("Все", config.particles == 0) { update(config.copy(particles = 0)) }
                BLGraphicsChip("Меньше", config.particles == 1) { update(config.copy(particles = 1)) }
                BLGraphicsChip("Минимум", config.particles == 2) { update(config.copy(particles = 2)) }
            }
        }

        Column(
            Modifier.fillMaxWidth().blLiquidGlass(RoundedCornerShape(16.dp)).padding(13.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Text("ЭФФЕКТЫ", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            BLToggleRow(
                "Мягкое освещение",
                "Сглаживает освещение блоков. Отключение может немного повысить FPS.",
                config.smoothLighting
            ) { update(config.copy(smoothLighting = it)) }
            BLThinDivider()
            BLToggleRow(
                "Тени сущностей",
                "Показывать тени мобов и других существ.",
                config.entityShadows
            ) { update(config.copy(entityShadows = it)) }
            BLThinDivider()
            BLToggleRow(
                "Вертикальная синхронизация",
                "Снижает разрывы изображения. На некоторых устройствах может увеличить задержку.",
                config.vsync
            ) { update(config.copy(vsync = it)) }
        }

        Column(
            Modifier.fillMaxWidth().blLiquidGlass(RoundedCornerShape(16.dp)).padding(13.dp),
            verticalArrangement = Arrangement.spacedBy(7.dp)
        ) {
            Text("ДОПОЛНИТЕЛЬНО", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            Text("MipMap: ${config.mipmapLevels}", color = Color.White, fontSize = 11.sp)
            Slider(
                value = config.mipmapLevels.toFloat(),
                onValueChange = { update(config.copy(mipmapLevels = it.roundToInt().coerceIn(0, 4))) },
                valueRange = 0f..4f,
                steps = 3
            )
            BLThinDivider()
            Text("Дальность сущностей: ${config.entityDistancePercent}%", color = Color.White, fontSize = 11.sp)
            Slider(
                value = config.entityDistancePercent.toFloat(),
                onValueChange = { update(config.copy(entityDistancePercent = it.roundToInt().coerceIn(50, 200))) },
                valueRange = 50f..200f,
                steps = 29
            )
            BLThinDivider()
            Text("Смешивание биомов: ${config.biomeBlendRadius}", color = Color.White, fontSize = 11.sp)
            Slider(
                value = config.biomeBlendRadius.toFloat(),
                onValueChange = { update(config.copy(biomeBlendRadius = it.roundToInt().coerceIn(0, 7))) },
                valueRange = 0f..7f,
                steps = 6
            )
        }

        Text(
            "Настройки сохраняются автоматически и применяются к выбранной сборке перед следующим запуском Minecraft. Отдельные параметры могут отсутствовать в старых версиях игры.",
            color = Color(0xFF89929E), fontSize = 10.sp, lineHeight = 14.sp
        )
    }
}

@Composable
private fun BLGraphicsChip(label: String, selected: Boolean, onClick: () -> Unit) {
    val shape = RoundedCornerShape(10.dp)
    Box(
        Modifier.clip(shape)
            .background(if (selected) Color.White else Color(0xFF20252D), shape)
            .border(1.dp, if (selected) Color.White else Color(0xFF39414B), shape)
            .clickable(onClick = onClick)
            .padding(horizontal = 12.dp, vertical = 9.dp)
    ) {
        Text(
            label,
            color = if (selected) Color(0xFF090B0E) else Color.White,
            fontSize = 10.sp,
            fontWeight = FontWeight.Bold,
            maxLines = 1
        )
    }
}
