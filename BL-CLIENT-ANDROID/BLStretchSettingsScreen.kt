package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.core.settings.BLStretchConfig
import com.israadev.nuxlauncher.core.settings.BLStretchPrefs

private val BLStretchText = Color.White
private val BLStretchMuted = Color.White.copy(alpha = 0.72f)
private val BLStretchSoft = Color.White.copy(alpha = 0.88f)

@Composable
fun BLStretchSettingsScreen(onNavigateBack: () -> Unit, modifier: Modifier = Modifier) {
    val context = LocalContext.current
    var cfg by remember(context) { mutableStateOf(BLStretchPrefs.load(context)) }
    val cardShape = RoundedCornerShape(16.dp)
    val controlShape = RoundedCornerShape(11.dp)
    val sliderColors = SliderDefaults.colors(
        thumbColor = Color.White,
        activeTrackColor = Color.White,
        inactiveTrackColor = Color.White.copy(alpha = 0.28f),
        disabledThumbColor = Color.White.copy(alpha = 0.58f),
        disabledActiveTrackColor = Color.White.copy(alpha = 0.34f),
        disabledInactiveTrackColor = Color.White.copy(alpha = 0.14f)
    )

    fun update(next: BLStretchConfig) {
        val width = if (next.widthPercent.isFinite()) next.widthPercent.coerceIn(50f, 150f) else 100f
        val mode = if (next.mode == "proportional") "proportional" else "free"
        val height = if (mode == "proportional") width
            else if (next.heightPercent.isFinite()) next.heightPercent.coerceIn(50f, 150f) else 100f
        val safe = next.copy(widthPercent = width, heightPercent = height, mode = mode)
        cfg = safe
        BLStretchPrefs.save(context, safe)
    }

    Column(
        modifier = modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 16.dp, vertical = 14.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                Text("РАСТЯГ", color = BLStretchText, fontWeight = FontWeight.ExtraBold, fontSize = 21.sp)
                Text(
                    "Настройка игрового разрешения",
                    color = BLStretchMuted,
                    fontSize = 11.sp
                )
            }
            Box(
                modifier = Modifier
                    .blHomeGlass(controlShape)
                    .clickable(onClick = onNavigateBack)
                    .padding(horizontal = 15.dp, vertical = 11.dp),
                contentAlignment = Alignment.Center
            ) {
                Text("Назад", color = BLStretchText, fontWeight = FontWeight.SemiBold, fontSize = 11.sp)
            }
        }

        Column(
            modifier = Modifier.fillMaxWidth().blHomeGlass(cardShape).padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(9.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text("Включить растяг", color = BLStretchText, fontWeight = FontWeight.Bold, fontSize = 14.sp)
                    Text(
                        "Изменяет размер игрового буфера Minecraft.",
                        color = BLStretchMuted,
                        fontSize = 10.sp,
                        lineHeight = 14.sp
                    )
                }
                Switch(
                    checked = cfg.enabled,
                    onCheckedChange = { update(cfg.copy(enabled = it)) },
                    colors = SwitchDefaults.colors(
                        checkedThumbColor = Color.White,
                        checkedTrackColor = Color.White.copy(alpha = 0.42f),
                        checkedBorderColor = Color.White.copy(alpha = 0.72f),
                        uncheckedThumbColor = Color.White.copy(alpha = 0.90f),
                        uncheckedTrackColor = Color.White.copy(alpha = 0.14f),
                        uncheckedBorderColor = Color.White.copy(alpha = 0.34f)
                    )
                )
            }
            Text(
                "Параметры применяются при следующем запуске игры. Fabric, Forge и NeoForge не нужны.",
                color = BLStretchMuted,
                fontSize = 10.sp,
                lineHeight = 14.sp
            )
            Row(
                modifier = Modifier.fillMaxWidth().blHomeGlass(RoundedCornerShape(10.dp)),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text("Состояние", color = BLStretchMuted, fontSize = 10.sp)
                Text(
                    if (cfg.enabled) "ВКЛЮЧЕНО" else "ВЫКЛЮЧЕНО",
                    color = BLStretchText,
                    fontWeight = FontWeight.Bold,
                    fontSize = 10.sp
                )
            }
        }

        Column(
            modifier = Modifier.fillMaxWidth().blHomeGlass(cardShape).padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Text("РЕЖИМ МАСШТАБИРОВАНИЯ", color = BLStretchText, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                listOf("free" to "Свободный", "proportional" to "С пропорциями").forEach { (id, label) ->
                    val selected = cfg.mode == id
                    Box(
                        modifier = Modifier
                            .weight(1f)
                            .blHomeGlass(controlShape, selected = selected)
                            .clickable {
                                update(
                                    if (id == "proportional") {
                                        cfg.copy(mode = id, heightPercent = cfg.widthPercent)
                                    } else {
                                        cfg.copy(mode = id)
                                    }
                                )
                            }
                            .padding(horizontal = 8.dp, vertical = 12.dp),
                        contentAlignment = Alignment.Center
                    ) {
                        Text(
                            label,
                            color = BLStretchText,
                            fontSize = 10.sp,
                            fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium
                        )
                    }
                }
            }
            Text(
                if (cfg.mode == "proportional")
                    "Ширина и высота изменяются одинаково — пропорции сохраняются."
                else
                    "Ширину и высоту можно настраивать независимо.",
                color = BLStretchMuted,
                fontSize = 10.sp,
                lineHeight = 14.sp
            )
        }

        Column(
            modifier = Modifier.fillMaxWidth().blHomeGlass(cardShape).padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(7.dp)
        ) {
            Text("ШИРИНА", color = BLStretchMuted, fontWeight = FontWeight.Bold, fontSize = 10.sp)
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Text("Масштаб по горизонтали", color = BLStretchSoft, fontSize = 11.sp)
                Spacer(Modifier.weight(1f))
                Text("${cfg.widthPercent.toInt()}%", color = BLStretchText, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            }
            Slider(
                value = cfg.widthPercent,
                onValueChange = { value ->
                    update(
                        cfg.copy(
                            widthPercent = value,
                            heightPercent = if (cfg.mode == "proportional") value else cfg.heightPercent
                        )
                    )
                },
                valueRange = 50f..150f,
                enabled = cfg.enabled,
                colors = sliderColors
            )

            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Text("Масштаб по вертикали", color = BLStretchSoft, fontSize = 11.sp)
                Spacer(Modifier.weight(1f))
                Text("${cfg.heightPercent.toInt()}%", color = BLStretchText, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            }
            Slider(
                value = cfg.heightPercent,
                onValueChange = { update(cfg.copy(heightPercent = it)) },
                valueRange = 50f..150f,
                enabled = cfg.enabled && cfg.mode == "free",
                colors = sliderColors
            )
            Text(
                if (!cfg.enabled) "Включи растяг, чтобы менять масштаб."
                else if (cfg.mode == "proportional") "Высота синхронизирована с шириной."
                else "Допустимый диапазон каждого параметра: 50–150%.",
                color = BLStretchMuted,
                fontSize = 10.sp,
                lineHeight = 14.sp
            )
        }

        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text("СБРОС ПАРАМЕТРОВ", color = BLStretchMuted, fontSize = 9.sp, fontWeight = FontWeight.Bold)
                Text("Вернуть ширину и высоту к 100%.", color = BLStretchMuted, fontSize = 10.sp)
            }
            Box(
                modifier = Modifier
                    .blHomeGlass(controlShape)
                    .clickable { update(BLStretchConfig(enabled = cfg.enabled)) }
                    .padding(horizontal = 14.dp, vertical = 10.dp),
                contentAlignment = Alignment.Center
            ) {
                Text("Сбросить", color = BLStretchText, fontWeight = FontWeight.SemiBold, fontSize = 10.sp)
            }
        }
    }
}
