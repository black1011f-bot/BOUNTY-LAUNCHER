package com.israadev.nuxlauncher.ui.components

import android.graphics.BitmapFactory
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.size
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.produceState
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.core.models.LauncherSettings
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/** Transparent, touch-through crosshair drawn above the Minecraft surface. */
@Composable
fun BLCrosshairOverlay(settings: LauncherSettings, visible: Boolean) {
    if (!visible || !settings.crosshairEnabled) return
    val imagePath = settings.crosshairImagePath
    val imageState = produceState<androidx.compose.ui.graphics.ImageBitmap?>(null, imagePath) {
        value = withContext(Dispatchers.IO) {
            if (imagePath.isBlank()) null else runCatching {
                BitmapFactory.decodeFile(imagePath)?.asImageBitmap()
            }.getOrNull()
        }
    }
    val sizeDp = settings.crosshairSizeDp.coerceIn(8, 96).dp
    val opacity = settings.crosshairOpacityPercent.coerceIn(10, 100) / 100f
    val tint = Color(settings.crosshairColorArgb)
    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
        when (settings.crosshairMode) {
            "image" -> imageState.value?.let { bitmap ->
                Image(bitmap, "Прицел", contentScale = ContentScale.Fit,
                    modifier = Modifier.size(sizeDp).alpha(opacity))
            }
            "symbol" -> Text(
                text = settings.crosshairSymbol.ifBlank { "+" }.take(4),
                color = tint,
                fontSize = (settings.crosshairSizeDp.coerceIn(8, 96) * 0.82f).sp,
                lineHeight = (settings.crosshairSizeDp.coerceIn(8, 96) * 0.9f).sp,
                fontWeight = FontWeight.Bold,
                modifier = Modifier.alpha(opacity)
            )
            else -> Canvas(Modifier.size(sizeDp).alpha(opacity)) {
                val cx = size.width / 2f
                val cy = size.height / 2f
                val gap = size.minDimension * 0.15f
                val end = size.minDimension * 0.43f
                val black = Color.Black.copy(alpha = 0.82f)
                val lines = listOf(
                    androidx.compose.ui.geometry.Offset(cx, cy - end) to androidx.compose.ui.geometry.Offset(cx, cy - gap),
                    androidx.compose.ui.geometry.Offset(cx, cy + gap) to androidx.compose.ui.geometry.Offset(cx, cy + end),
                    androidx.compose.ui.geometry.Offset(cx - end, cy) to androidx.compose.ui.geometry.Offset(cx - gap, cy),
                    androidx.compose.ui.geometry.Offset(cx + gap, cy) to androidx.compose.ui.geometry.Offset(cx + end, cy)
                )
                lines.forEach { (start, finish) ->
                    drawLine(black, start, finish, 4.dp.toPx(), cap = StrokeCap.Round)
                    drawLine(tint, start, finish, 2.dp.toPx(), cap = StrokeCap.Round)
                }
                drawCircle(black, 2.4.dp.toPx())
                drawCircle(tint, 1.2.dp.toPx())
            }
        }
    }
}
