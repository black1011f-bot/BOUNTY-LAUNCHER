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
import com.israadev.nuxlauncher.core.settings.BLCrosshairConfig
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/** Touch-through overlay rendered above the Minecraft surface while the world is active. */
@Composable
fun BLCrosshairOverlay(config: BLCrosshairConfig, visible: Boolean) {
    if (!visible || !config.enabled) return

    val imagePath = config.imagePath
    val imageState = produceState<androidx.compose.ui.graphics.ImageBitmap?>(null, imagePath) {
        value = withContext(Dispatchers.IO) {
            if (imagePath.isBlank()) null else runCatching {
                BitmapFactory.decodeFile(imagePath)?.asImageBitmap()
            }.getOrNull()
        }
    }
    val tintBase = when (config.colorId) {
        "black" -> Color.Black
        "graphite" -> Color(0xFF697380)
        else -> Color.White
    }
    val tint = tintBase.copy(alpha = config.opacity.coerceIn(0.15f, 1f))
    val arm = config.sizeDp.coerceIn(3f, 64f)
    val gap = config.gapDp.coerceIn(0f, 12f)
    val thickness = config.thicknessDp.coerceIn(1f, 6f)
    val canvasSize = (arm * 2f + gap * 2f + thickness * 2f).dp

    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
        when (config.shape) {
            "image" -> imageState.value?.let { bitmap ->
                Image(
                    bitmap = bitmap,
                    contentDescription = "Собственный прицел",
                    contentScale = ContentScale.Fit,
                    modifier = Modifier.size((arm * 2f).dp).alpha(config.opacity.coerceIn(0.15f, 1f))
                )
            }
            "symbol" -> Text(
                text = config.symbol.ifBlank { "+" }.take(4),
                color = tint,
                fontSize = (arm * 2f).sp,
                lineHeight = (arm * 2.1f).sp,
                fontWeight = FontWeight.Bold
            )
            else -> Canvas(Modifier.size(canvasSize).alpha(config.opacity.coerceIn(0.15f, 1f))) {
                val cx = size.width / 2f
                val cy = size.height / 2f
                val armPx = arm.dp.toPx()
                val gapPx = gap.dp.toPx()
                val stroke = thickness.dp.toPx()
                when (config.shape) {
                    "dot" -> drawCircle(tint, radius = maxOf(stroke, armPx * 0.18f), center = androidx.compose.ui.geometry.Offset(cx, cy))
                    "circle" -> drawCircle(
                        tint, radius = armPx, center = androidx.compose.ui.geometry.Offset(cx, cy),
                        style = androidx.compose.ui.graphics.drawscope.Stroke(width = stroke)
                    )
                    else -> {
                        val c = androidx.compose.ui.geometry.Offset(cx, cy)
                        val segments = listOf(
                            androidx.compose.ui.geometry.Offset(cx - gapPx - armPx, cy) to androidx.compose.ui.geometry.Offset(cx - gapPx, cy),
                            androidx.compose.ui.geometry.Offset(cx + gapPx, cy) to androidx.compose.ui.geometry.Offset(cx + gapPx + armPx, cy),
                            androidx.compose.ui.geometry.Offset(cx, cy - gapPx - armPx) to androidx.compose.ui.geometry.Offset(cx, cy - gapPx),
                            androidx.compose.ui.geometry.Offset(cx, cy + gapPx) to androidx.compose.ui.geometry.Offset(cx, cy + gapPx + armPx)
                        )
                        segments.forEach { (start, end) ->
                            drawLine(tint, start, end, strokeWidth = stroke, cap = StrokeCap.Round)
                        }
                    }
                }
            }
        }
    }
}
