package com.israadev.nuxlauncher.ui.screens

import android.graphics.BitmapFactory
import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.core.models.LauncherSettings
import com.israadev.nuxlauncher.core.settings.SettingsManager
import com.israadev.nuxlauncher.ui.components.BLCrosshairOverlay
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.io.FileOutputStream

@Composable
fun BLCrosshairSettingsScreen() {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val settings by SettingsManager.settings.collectAsState()
    var status by remember { mutableStateOf("Прицел появится в центре Minecraft во время игры.") }

    fun update(next: LauncherSettings) = SettingsManager.updateSettings(context, next)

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
                        "Выбери корректное PNG размером до 2048×2048."
                    }
                    val target = File(folder, "custom.png")
                    if (target.exists()) target.delete()
                    check(temp.renameTo(target)) { "Не удалось сохранить PNG." }
                    target.absolutePath
                }
            }
            result.onSuccess { path ->
                update(SettingsManager.settings.value.copy(
                    crosshairEnabled = true, crosshairMode = "image", crosshairImagePath = path
                ))
                status = "Свой PNG установлен."
            }.onFailure { error ->
                status = error.message ?: "Не удалось загрузить изображение."
            }
        }
    }

    Column(
        modifier = Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Text("ПРИЦЕЛ", fontSize = 18.sp, fontWeight = FontWeight.Black, color = Color.White)
            Text("Настрой внешний вид прицела, который отображается поверх Minecraft.",
                fontSize = 12.sp, color = Color(0xFFAAAAAA))
        }

        Row(
            modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp))
                .background(Color(0xFF17191D)).padding(12.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column(Modifier.weight(1f)) {
                Text("Показывать прицел", color = Color.White, fontWeight = FontWeight.Bold)
                Text("Только во время игры, когда открыт игровой мир.", color = Color(0xFFAAAAAA), fontSize = 11.sp)
            }
            Switch(settings.crosshairEnabled, { update(settings.copy(crosshairEnabled = it)) })
        }

        Column(
            modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp))
                .background(Color(0xFF17191D)).padding(12.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Text("Тип прицела", color = Color.White, fontWeight = FontWeight.Bold)
            Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                FilterChip(settings.crosshairMode == "default",
                    { update(settings.copy(crosshairMode = "default")) }, label = { Text("Стандартный") })
                FilterChip(settings.crosshairMode == "image",
                    { update(settings.copy(crosshairMode = "image")) }, label = { Text("Изображение") })
                FilterChip(settings.crosshairMode == "symbol",
                    { update(settings.copy(crosshairMode = "symbol")) }, label = { Text("Буква / символ") })
            }

            if (settings.crosshairMode == "image") {
                Text(
                    if (settings.crosshairImagePath.isNotBlank() && File(settings.crosshairImagePath).exists())
                        "PNG загружен" else "Изображение ещё не выбрано",
                    color = Color(0xFFBDBDBD), fontSize = 12.sp
                )
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(onClick = { imagePicker.launch("image/png") }) { Text("Загрузить PNG") }
                    if (settings.crosshairImagePath.isNotBlank()) {
                        OutlinedButton(onClick = {
                            scope.launch {
                                withContext(Dispatchers.IO) { File(settings.crosshairImagePath).delete() }
                                update(settings.copy(crosshairImagePath = "", crosshairMode = "default"))
                                status = "Свой PNG удалён."
                            }
                        }) { Text("Удалить") }
                    }
                }
            }

            if (settings.crosshairMode == "symbol") {
                OutlinedTextField(
                    value = settings.crosshairSymbol,
                    onValueChange = { update(settings.copy(crosshairSymbol = it.take(4))) },
                    modifier = Modifier.fillMaxWidth(),
                    label = { Text("Буква или символ") },
                    singleLine = true,
                    placeholder = { Text("Например: +, ×, A, ✦") }
                )
                Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                    listOf("+", "×", "⊕", "✦", "◎", "•", "A", "X").forEach { glyph ->
                        FilterChip(settings.crosshairSymbol == glyph,
                            { update(settings.copy(crosshairSymbol = glyph)) }, label = { Text(glyph) })
                    }
                }
            }
        }

        Column(
            modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp))
                .background(Color(0xFF17191D)).padding(12.dp),
            verticalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            Text("Размер · \${settings.crosshairSizeDp} dp", color = Color.White, fontWeight = FontWeight.Bold)
            Slider(settings.crosshairSizeDp.coerceIn(8, 96).toFloat(),
                { update(settings.copy(crosshairSizeDp = it.toInt().coerceIn(8, 96))) },
                valueRange = 8f..96f)
            Text("Прозрачность · \${settings.crosshairOpacityPercent}%", color = Color.White, fontWeight = FontWeight.Bold)
            Slider(settings.crosshairOpacityPercent.coerceIn(10, 100).toFloat(),
                { update(settings.copy(crosshairOpacityPercent = it.toInt().coerceIn(10, 100))) },
                valueRange = 10f..100f)
        }

        Column(
            modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp))
                .background(Color(0xFF17191D)).padding(12.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            Text("Предпросмотр", color = Color.White, fontWeight = FontWeight.Bold)
            Box(
                modifier = Modifier.fillMaxWidth().height(100.dp).clip(RoundedCornerShape(10.dp))
                    .background(Color(0xFF34383F)).border(1.dp, Color(0xFF555B65), RoundedCornerShape(10.dp)),
                contentAlignment = Alignment.Center
            ) {
                BLCrosshairOverlay(settings.copy(crosshairEnabled = true), visible = true)
            }
        }
        Text(status, color = Color(0xFFBDBDBD), fontSize = 11.sp)
    }
}
