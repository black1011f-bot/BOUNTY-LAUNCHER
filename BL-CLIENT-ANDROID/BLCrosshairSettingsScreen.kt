package com.israadev.nuxlauncher.ui.screens

import android.graphics.BitmapFactory
import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.core.settings.BLCrosshairConfig
import com.israadev.nuxlauncher.core.settings.BLCrosshairPrefs
import com.israadev.nuxlauncher.ui.components.BLCrosshairOverlay
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.io.FileOutputStream

@Composable
fun BLCrosshairSettingsScreen(
    onNavigateBack: () -> Unit,
    modifier: Modifier = Modifier
) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var cfg by remember(context) { mutableStateOf(BLCrosshairPrefs.load(context)) }
    var status by remember { mutableStateOf("") }

    fun update(next: BLCrosshairConfig) {
        cfg = next
        BLCrosshairPrefs.save(context, next)
    }

    val imagePicker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri: Uri? ->
        if (uri != null) scope.launch {
            val result = runCatching {
                withContext(Dispatchers.IO) {
                    val folder = File(context.filesDir, "crosshair").apply { mkdirs() }
                    val temp = File(folder, "custom.png.tmp")
                    context.contentResolver.openInputStream(uri).use { input ->
                        requireNotNull(input) { "Не удалось открыть изображение." }
                        FileOutputStream(temp).use { output -> input.copyTo(output) }
                    }
                    require(temp.length() in 1..(2L * 1024L * 1024L)) { "PNG должен быть не больше 2 МБ." }
                    val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
                    BitmapFactory.decodeFile(temp.absolutePath, bounds)
                    require(bounds.outWidth in 1..2048 && bounds.outHeight in 1..2048 &&
                        bounds.outMimeType == "image/png") {
                        "Выбери корректный PNG размером до 2048×2048."
                    }
                    val target = File(folder, "custom.png")
                    if (target.exists()) target.delete()
                    check(temp.renameTo(target)) { "Не удалось сохранить PNG." }
                    target.absolutePath
                }
            }
            result.onSuccess { path ->
                update(cfg.copy(enabled = true, shape = "image", imagePath = path))
                status = "Собственный PNG установлен."
            }.onFailure { error ->
                status = error.message ?: "Не удалось загрузить изображение."
            }
        }
    }

    val shapeOptions = listOf(
        "cross" to "Крест",
        "dot" to "Точка",
        "circle" to "Круг",
        "image" to "PNG",
        "symbol" to "Символ"
    )
    val panel = RoundedCornerShape(18.dp)
    Column(
        modifier = modifier.fillMaxSize().background(Color.Black).verticalScroll(rememberScrollState()).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("Прицел", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 21.sp)
                Text("Настройка прицела поверх игрового мира.", color = Color.White.copy(alpha = 0.62f), fontSize = 12.sp)
            }
            Box(
                Modifier.clip(RoundedCornerShape(12.dp)).background(Color.White)
                    .clickable(onClick = onNavigateBack).padding(horizontal = 16.dp, vertical = 9.dp)
            ) {
                Text("Назад", color = Color.Black, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            }
        }

        Column(Modifier.fillMaxWidth().clip(panel).background(Color(0xFF15171B)).padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("Показывать прицел", color = Color.White, fontWeight = FontWeight.SemiBold)
                    Text("Появляется прямо поверх Minecraft во время игры.", color = Color.White.copy(alpha = 0.60f), fontSize = 11.sp)
                }
                Switch(checked = cfg.enabled, onCheckedChange = { update(cfg.copy(enabled = it)) })
            }
        }

        Column(Modifier.fillMaxWidth().clip(panel).background(Color(0xFF15171B)).padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(9.dp)) {
            Text("Тип прицела", color = Color.White, fontWeight = FontWeight.Bold)
            Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                shapeOptions.forEach { (id, label) ->
                    val active = cfg.shape == id
                    Box(
                        Modifier.clip(RoundedCornerShape(10.dp))
                            .background(if (active) Color.White else Color.Black.copy(alpha = 0.35f))
                            .border(1.dp, Color.White.copy(alpha = if (active) 1f else 0.25f), RoundedCornerShape(10.dp))
                            .clickable { update(cfg.copy(shape = id)) }
                            .padding(horizontal = 12.dp, vertical = 9.dp)
                    ) {
                        Text(label, color = if (active) Color.Black else Color.White, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                    }
                }
            }

            if (cfg.shape == "image") {
                Text(
                    if (cfg.imagePath.isNotBlank() && File(cfg.imagePath).exists()) "PNG загружен" else "Своё изображение ещё не выбрано",
                    color = Color.White.copy(alpha = 0.7f), fontSize = 11.sp
                )
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(onClick = { imagePicker.launch("image/png") }) { Text("Загрузить PNG") }
                    if (cfg.imagePath.isNotBlank()) {
                        OutlinedButton(onClick = {
                            scope.launch {
                                withContext(Dispatchers.IO) { File(cfg.imagePath).delete() }
                                update(cfg.copy(shape = "cross", imagePath = ""))
                                status = "PNG удалён."
                            }
                        }) { Text("Удалить") }
                    }
                }
            }

            if (cfg.shape == "symbol") {
                OutlinedTextField(
                    value = cfg.symbol,
                    onValueChange = { update(cfg.copy(symbol = it.take(4))) },
                    modifier = Modifier.fillMaxWidth(),
                    label = { Text("Буква или символ") },
                    singleLine = true,
                    placeholder = { Text("Например: +, ×, A, ✦") }
                )
                Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    listOf("+", "×", "⊕", "✦", "◎", "•", "A", "X").forEach { glyph ->
                        FilterChip(
                            selected = cfg.symbol == glyph,
                            onClick = { update(cfg.copy(symbol = glyph)) },
                            label = { Text(glyph) }
                        )
                    }
                }
            }
        }

        Column(Modifier.fillMaxWidth().clip(panel).background(Color(0xFF15171B)).padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text("Размер: \${cfg.sizeDp.toInt()} dp", color = Color.White, fontSize = 12.sp, fontWeight = FontWeight.Bold)
            Slider(value = cfg.sizeDp, onValueChange = { update(cfg.copy(sizeDp = it)) }, valueRange = 3f..64f)
            if (cfg.shape != "image" && cfg.shape != "symbol") {
                Text("Толщина: \${cfg.thicknessDp.toInt()} dp", color = Color.White, fontSize = 12.sp)
                Slider(value = cfg.thicknessDp, onValueChange = { update(cfg.copy(thicknessDp = it)) }, valueRange = 1f..6f)
                Text("Зазор: \${cfg.gapDp.toInt()} dp", color = Color.White, fontSize = 12.sp)
                Slider(value = cfg.gapDp, onValueChange = { update(cfg.copy(gapDp = it)) }, valueRange = 0f..12f)
            }
            Text("Прозрачность: \${(cfg.opacity * 100).toInt()}%", color = Color.White, fontSize = 12.sp)
            Slider(value = cfg.opacity, onValueChange = { update(cfg.copy(opacity = it)) }, valueRange = 0.15f..1f)
            Text("Цвет", color = Color.White, fontWeight = FontWeight.Bold)
            Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                listOf("white" to "Белый", "black" to "Чёрный", "graphite" to "Графит").forEach { (id, label) ->
                    val active = cfg.colorId == id
                    Box(
                        Modifier.clip(RoundedCornerShape(10.dp))
                            .background(if (active) Color.White else Color.Black.copy(alpha = 0.35f))
                            .border(1.dp, Color.White.copy(alpha = 0.25f), RoundedCornerShape(10.dp))
                            .clickable { update(cfg.copy(colorId = id)) }
                            .padding(horizontal = 12.dp, vertical = 9.dp)
                    ) {
                        Text(label, color = if (active) Color.Black else Color.White, fontSize = 12.sp)
                    }
                }
            }
        }

        Column(Modifier.fillMaxWidth().clip(panel).background(Color(0xFF15171B)).padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Предпросмотр", color = Color.White, fontWeight = FontWeight.Bold)
            Box(
                Modifier.fillMaxWidth().height(104.dp).clip(RoundedCornerShape(12.dp))
                    .background(Color(0xFF3B414A)).border(1.dp, Color.White.copy(alpha = 0.15f), RoundedCornerShape(12.dp)),
                contentAlignment = Alignment.Center
            ) {
                BLCrosshairOverlay(config = cfg.copy(enabled = true), visible = true)
            }
        }
        if (status.isNotBlank()) Text(status, color = Color.White.copy(alpha = 0.7f), fontSize = 11.sp)
    }
}
