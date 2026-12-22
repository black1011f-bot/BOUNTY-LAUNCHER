package com.israadev.nuxlauncher.ui.dialogs

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Download
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import java.util.Locale

private val BLDownloadCard = Color(0xFF151A21)
private val BLDownloadLine = Color(0xFF343D47)
private val BLDownloadWhite = Color(0xFFF2F4F7)
private val BLDownloadMuted = Color(0xFFADB6C1)
private val BLDownloadAction = Color(0xFF353D47)
private val BLByteAmount = Regex(
    """([0-9]+(?:[.,][0-9]+)?)\s*/\s*([0-9]+(?:[.,][0-9]+)?)\s*(?:MB|МБ)""",
    RegexOption.IGNORE_CASE
)

@Composable
fun NuxDownloadProgressDialog(
    instanceName: String,
    progress: Float,
    message: String,
    onDismissRequest: () -> Unit = {},
    onCancel: (() -> Unit)? = null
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
        .find(message)?.let { "${it.groupValues[1]} / ${it.groupValues[2]} файлов" }

    BackHandler(enabled = true) { }
    Dialog(
        onDismissRequest = onDismissRequest,
        properties = DialogProperties(
            usePlatformDefaultWidth = false,
            dismissOnBackPress = false,
            dismissOnClickOutside = false
        )
    ) {
        Box(
            modifier = Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.76f)),
            contentAlignment = Alignment.Center
        ) {
            Surface(
                modifier = Modifier.widthIn(max = 560.dp).fillMaxWidth().padding(horizontal = 19.dp),
                shape = RoundedCornerShape(23.dp),
                color = BLDownloadCard,
                border = androidx.compose.foundation.BorderStroke(1.dp, BLDownloadLine),
                shadowElevation = 18.dp
            ) {
                Column(
                    modifier = Modifier.fillMaxWidth().padding(19.dp),
                    verticalArrangement = Arrangement.spacedBy(14.dp)
                ) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        Surface(
                            modifier = Modifier.size(42.dp),
                            shape = RoundedCornerShape(12.dp),
                            color = Color(0xFF252D37)
                        ) {
                            Box(contentAlignment = Alignment.Center) {
                                Icon(Icons.Outlined.Download, null, tint = BLDownloadWhite,
                                    modifier = Modifier.size(22.dp))
                            }
                        }
                        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                            Text("УСТАНОВКА MINECRAFT", color = BLDownloadWhite,
                                fontSize = 13.sp, fontWeight = FontWeight.ExtraBold, letterSpacing = 0.35.sp)
                            Text("BL-CLIENT", color = BLDownloadMuted,
                                fontSize = 10.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.8.sp)
                        }
                        Text("$percent%", color = BLDownloadWhite,
                            fontSize = 19.sp, fontWeight = FontWeight.Black)
                    }

                    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text(instanceName, color = BLDownloadWhite, fontSize = 21.sp,
                            lineHeight = 25.sp, fontWeight = FontWeight.Bold,
                            maxLines = 2, overflow = TextOverflow.Ellipsis)
                        Text("Устанавливаем выбранную сборку", color = BLDownloadMuted, fontSize = 12.sp)
                    }

                    LinearProgressIndicator(
                        progress = { fraction },
                        modifier = Modifier.fillMaxWidth().height(9.dp).clip(RoundedCornerShape(20.dp)),
                        color = Color(0xFFE7EBF0),
                        trackColor = Color(0xFF303741)
                    )

                    Surface(
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(14.dp),
                        color = Color(0xFF20262E),
                        border = androidx.compose.foundation.BorderStroke(1.dp, BLDownloadLine)
                    ) {
                        Column(Modifier.fillMaxWidth().padding(13.dp),
                            verticalArrangement = Arrangement.spacedBy(5.dp)) {
                            Text(
                                when {
                                    amountText != null -> "СКАЧАНО ДЛЯ ТЕКУЩЕГО ЭТАПА"
                                    fileCount != null -> "ОБРАБОТАНО ФАЙЛОВ"
                                    else -> "ТЕКУЩИЙ ЭТАП"
                                },
                                color = BLDownloadMuted, fontSize = 10.sp,
                                fontWeight = FontWeight.Bold, letterSpacing = 0.6.sp
                            )
                            Text(amountText ?: fileCount ?: "Подготовка файлов",
                                color = BLDownloadWhite, fontSize = 18.sp,
                                lineHeight = 22.sp, fontWeight = FontWeight.Bold)
                            Text(
                                message.ifBlank { "Подготовка файлов Minecraft..." },
                                color = BLDownloadMuted, fontSize = 13.sp, lineHeight = 18.sp,
                                maxLines = 4, overflow = TextOverflow.Ellipsis
                            )
                        }
                    }

                    if (onCancel != null) {
                        Button(
                            onClick = onCancel,
                            modifier = Modifier.fillMaxWidth().height(48.dp),
                            shape = RoundedCornerShape(12.dp),
                            colors = ButtonDefaults.buttonColors(
                                containerColor = BLDownloadAction, contentColor = BLDownloadWhite
                            )
                        ) {
                            Text("ОТМЕНИТЬ УСТАНОВКУ", fontSize = 12.sp,
                                fontWeight = FontWeight.Bold, letterSpacing = 0.25.sp)
                        }
                    }
                }
            }
        }
    }
}
