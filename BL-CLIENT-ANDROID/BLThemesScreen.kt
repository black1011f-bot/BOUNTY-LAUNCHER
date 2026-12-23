package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Slider
import androidx.compose.material3.Switch
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.core.settings.SettingsManager
import kotlin.math.roundToInt

@Composable
fun BLThemesScreen(onNavigateBack: () -> Unit, modifier: Modifier = Modifier) {
    val context = LocalContext.current
    val settings by SettingsManager.settings.collectAsState()
    val shape = RoundedCornerShape(15.dp)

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
                Text("ОФОРМЛЕНИЕ", color = Color.White, fontWeight = FontWeight.ExtraBold, fontSize = 19.sp)
                Text("Настрой внешний вид BOUNTY CLIENT", color = Color(0xFFADB6C1), fontSize = 11.sp)
            }
            BLBackAction(onNavigateBack)
        }

        Column(Modifier.fillMaxWidth().clip(shape).background(Color(0xFF171C22))
            .border(1.dp, Color(0xFF343C46), shape).padding(13.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Text("ЧЁРНО-БЕЛАЯ ТЕМА", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 13.sp)
            Text(
                "Основная палитра закреплена: чёрный фон, графитовые панели и белый текст. Цветные акценты отключены.",
                color = Color(0xFFADB6C1), fontSize = 10.sp, lineHeight = 14.sp
            )
            BLThinDivider()
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("Плавные анимации", color = Color.White, fontWeight = FontWeight.SemiBold, fontSize = 13.sp)
                    Text("Переходы между разделами и экранами.", color = Color(0xFFADB6C1), fontSize = 10.sp)
                }
                Switch(settings.uiAnimations, { update(settings.copy(uiAnimations = it)) })
            }
            BLThinDivider()
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("Контуры карточек", color = Color.White, fontWeight = FontWeight.SemiBold, fontSize = 13.sp)
                    Text("Тонкая светлая граница вокруг панелей.", color = Color(0xFFADB6C1), fontSize = 10.sp)
                }
                Switch(settings.outlineOn, { update(settings.copy(outlineOn = it)) })
            }
        }

        Column(Modifier.fillMaxWidth().clip(shape).background(Color(0xFF171C22))
            .border(1.dp, Color(0xFF343C46), shape).padding(13.dp),
            verticalArrangement = Arrangement.spacedBy(7.dp)) {
            Text("МАСШТАБ И ПРОЗРАЧНОСТЬ", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 13.sp)
            Text("Масштаб интерфейса: ${settings.uiScalePercent}%", color = Color.White, fontSize = 11.sp)
            Slider(
                value = settings.uiScalePercent.toFloat(),
                onValueChange = { update(settings.copy(uiScalePercent = it.roundToInt().coerceIn(80, 130))) },
                valueRange = 80f..130f
            )
            BLThinDivider()
            Text("Непрозрачность панелей: ${settings.panelOpacityPct}%", color = Color.White, fontSize = 11.sp)
            Slider(
                value = settings.panelOpacityPct.toFloat(),
                onValueChange = { update(settings.copy(panelOpacityPct = it.roundToInt().coerceIn(45, 100))) },
                valueRange = 45f..100f
            )
            BLThinDivider()
            Text("Затемнение фона: ${settings.bgDim}%", color = Color.White, fontSize = 11.sp)
            Slider(
                value = settings.bgDim.toFloat(),
                onValueChange = { update(settings.copy(bgDim = it.roundToInt().coerceIn(0, 90))) },
                valueRange = 0f..90f
            )
        }
    }
}
