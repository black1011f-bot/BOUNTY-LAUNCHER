package com.israadev.nuxlauncher.ui.dialogs

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Download
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import com.israadev.nuxlauncher.ui.i18n.Text
import java.util.Locale

private val BLDownloadCard = Color(0xD90A0A0A)
private val BLDownloadLine = Color(0x66FFFFFF)
private val BLDownloadWhite = Color(0xFFF2F4F7)
private val BLDownloadMuted = Color(0xFFD0D0D0)
private val BLDownloadAction = Color(0x26FFFFFF)
private val BLByteAmount = Regex(
    """([0-9]+(?:[.,][0-9]+)?)\s*/\s*([0-9]+(?:[.,][0-9]+)?)\s*(?:MB|МБ)""",
    RegexOption.IGNORE_CASE
)

@Composable
fun NuxDownloadProgressDialog(
    instanceName: String,
    progress: Float,
    message: String,
    paused: Boolean,
    onDismissRequest: () -> Unit,
    onPauseResume: () -> Unit,
    onCancel: () -> Unit
) {
    val fraction = progress.coerceIn(0f, 1f)
    val percent = (fraction * 100f).toInt()
    val byteMatch = BLByteAmount.find(message)
    val amountText = byteMatch?.let {
        val done = it.groupValues[1].replace(',', '.').toDoubleOrNull() ?: 0.0
        val total = it.groupValues[2].replace(',', '.').toDoubleOrNull() ?: 0.0
        String.format(Locale.US, "%.1f МБ / %.1f МБ", done, total)
    }
    val fileCount = Regex("""(\d+)\s*/\s*(\d+)\s*(?:файлов|файла|файл)?""", RegexOption.IGNORE_CASE)
        .find(message)?.let { it.groupValues[1] + " / " + it.groupValues[2] + " файлов" }

    BackHandler(enabled = true) { onDismissRequest() }
    Dialog(
        onDismissRequest = onDismissRequest,
        properties = DialogProperties(usePlatformDefaultWidth = false, dismissOnBackPress = true, dismissOnClickOutside = false)
    ) {
        Box(Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.80f)), contentAlignment = Alignment.Center) {
            Surface(
                modifier = Modifier.widthIn(max = 520.dp).fillMaxWidth().padding(horizontal = 16.dp),
                shape = RoundedCornerShape(22.dp),
                color = BLDownloadCard,
                border = androidx.compose.foundation.BorderStroke(
                    1.dp,
                    Brush.linearGradient(
                        listOf(Color.White.copy(alpha = 0.46f), Color.White.copy(alpha = 0.12f), Color.White.copy(alpha = 0.30f))
                    )
                ),
                shadowElevation = 18.dp
            ) {
                Column(Modifier.fillMaxWidth().padding(18.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                        Surface(
                            modifier = Modifier.padding(end = 10.dp).height(42.dp).widthIn(min = 42.dp),
                            shape = RoundedCornerShape(12.dp), color = Color.White.copy(alpha = 0.10f),
                            border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.24f))
                        ) {
                            Box(contentAlignment = Alignment.Center) {
                                Icon(Icons.Outlined.Download, null, tint = BLDownloadWhite)
                            }
                        }
                        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                            Text("УСТАНОВКА MINECRAFT", color = BLDownloadWhite, fontSize = 13.sp,
                                fontWeight = FontWeight.ExtraBold, letterSpacing = 0.35.sp)
                            Text("BL-CLIENT", color = BLDownloadMuted, fontSize = 10.sp,
                                fontWeight = FontWeight.Bold, letterSpacing = 0.8.sp)
                        }
                        Text(percent.toString() + "%", color = BLDownloadWhite, fontSize = 19.sp, fontWeight = FontWeight.Black)
                    }
                    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text(instanceName, color = BLDownloadWhite, fontSize = 21.sp, lineHeight = 25.sp,
                            fontWeight = FontWeight.Bold, maxLines = 2, overflow = TextOverflow.Ellipsis)
                        Text("Установка продолжается в фоне, пока телефон включён и есть интернет.",
                            color = BLDownloadMuted, fontSize = 12.sp, lineHeight = 17.sp)
                    }
                    LinearProgressIndicator(
                        progress = { fraction },
                        modifier = Modifier.fillMaxWidth().height(9.dp).clip(RoundedCornerShape(20.dp)),
                        color = Color(0xFFE7EBF0), trackColor = Color(0xFF303741)
                    )
                    Surface(
                        modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape(14.dp),
                        color = Color.White.copy(alpha = 0.075f),
                        border = androidx.compose.foundation.BorderStroke(
                            1.dp, Brush.linearGradient(
                                listOf(Color.White.copy(alpha = 0.28f), Color.White.copy(alpha = 0.10f))
                            )
                        )
                    ) {
                        Column(Modifier.fillMaxWidth().padding(13.dp), verticalArrangement = Arrangement.spacedBy(5.dp)) {
                            Text(when {
                                amountText != null -> "СКАЧАНО ДЛЯ ТЕКУЩЕГО ЭТАПА"
                                fileCount != null -> "ОБРАБОТАНО ФАЙЛОВ"
                                else -> "ТЕКУЩИЙ ЭТАП"
                            }, color = BLDownloadMuted, fontSize = 10.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.6.sp)
                            Text(amountText ?: fileCount ?: "Подготовка файлов", color = BLDownloadWhite,
                                fontSize = 18.sp, lineHeight = 22.sp, fontWeight = FontWeight.Bold)
                            Text(message.ifBlank { "Подготовка файлов Minecraft..." }, color = BLDownloadMuted,
                                fontSize = 13.sp, lineHeight = 18.sp, maxLines = 4, overflow = TextOverflow.Ellipsis)
                        }
                    }
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        OutlinedButton(onClick = onPauseResume, modifier = Modifier.weight(1f).height(46.dp),
                            shape = RoundedCornerShape(13.dp),
                            border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.32f)),
                            colors = ButtonDefaults.outlinedButtonColors(
                                containerColor = Color.White.copy(alpha = 0.075f), contentColor = Color.White
                            )) {
                            Text(if (paused) "ПРОДОЛЖИТЬ" else "ПАУЗА",
                                fontSize = 10.sp, fontWeight = FontWeight.Bold, maxLines = 1)
                        }
                        Button(onClick = onCancel, modifier = Modifier.weight(1f).height(46.dp),
                            shape = RoundedCornerShape(13.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = Color.White, contentColor = Color.Black)) {
                            Text("ОТМЕНИТЬ УСТАНОВКУ", fontSize = 10.sp, fontWeight = FontWeight.Bold, maxLines = 1)
                        }
                    }
                    TextButton(onClick = onDismissRequest, modifier = Modifier.fillMaxWidth()) {
                        Text("СВЕРНУТЬ — ЗАГРУЗКА ПРОДОЛЖИТСЯ", color = BLDownloadMuted, fontSize = 10.sp, fontWeight = FontWeight.Bold)
                    }
                }
            }
        }
    }
}

@Composable
fun DownloadMiniBar(instanceName: String, progress: Float, paused: Boolean, onClick: () -> Unit, modifier: Modifier = Modifier) {
    Surface(
        modifier = modifier.clickable(onClick = onClick),
        color = Color(0xD90A0A0A), shape = RoundedCornerShape(15.dp),
        border = androidx.compose.foundation.BorderStroke(
            1.dp, Brush.linearGradient(
                listOf(Color.White.copy(alpha = 0.38f), Color.White.copy(alpha = 0.10f), Color.White.copy(alpha = 0.24f))
            )
        ), shadowElevation = 8.dp
    ) {
        Column(Modifier.padding(horizontal = 13.dp, vertical = 9.dp).widthIn(min = 180.dp, max = 360.dp),
            verticalArrangement = Arrangement.spacedBy(5.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("ЗАГРУЗКА MINECRAFT", color = BLDownloadWhite, fontSize = 10.sp,
                    fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
                Text(if (paused) "ПАУЗА" else (progress.coerceIn(0f,1f)*100f).toInt().toString()+"%",
                    color = BLDownloadMuted, fontSize = 10.sp, fontWeight = FontWeight.Bold)
            }
            Text(instanceName, color = BLDownloadMuted, fontSize = 11.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
            LinearProgressIndicator(progress = { progress.coerceIn(0f,1f) },
                modifier = Modifier.fillMaxWidth().height(4.dp).clip(RoundedCornerShape(8.dp)),
                color = Color.White, trackColor = Color(0xFF303741))
        }
    }
}
