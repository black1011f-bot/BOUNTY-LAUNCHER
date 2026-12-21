package com.bountygaming.launchermobile

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin

@Composable
fun WinterSnow(modifier: Modifier = Modifier, density: Float = 1f) {
    val transition = rememberInfiniteTransition(label = "snow")
    val phase by transition.animateFloat(
        initialValue = 0f, targetValue = 1f,
        animationSpec = infiniteRepeatable(tween(18000, easing = LinearEasing), RepeatMode.Restart),
        label = "snowPhase"
    )
    Canvas(modifier) {
        val count = (34 * density).toInt().coerceIn(12, 42)
        for (i in 0 until count) {
            val seed = i * 73.17f
            val x = ((seed * 17.31f) % size.width + size.width) % size.width
            val baseY = ((seed * 29.73f) % size.height + size.height) % size.height
            val y = (baseY + phase * (size.height + 24f)) % (size.height + 24f) - 12f
            val radius = 1.1f + (i % 4) * 0.45f
            drawCircle(Color(0x99DDF4FF), radius, Offset(x + sin(phase * 2f * PI.toFloat() + i) * 5f, y))
        }
    }
}

@Composable
fun AnimatedBrandTitle() {
    val transition = rememberInfiniteTransition(label = "brand")
    val phase by transition.animateFloat(
        initialValue = -260f, targetValue = 520f,
        animationSpec = infiniteRepeatable(tween(4200, easing = LinearEasing), RepeatMode.Restart),
        label = "brandShimmer"
    )
    Text(
        text = "BL-Launcher",
        fontSize = 19.sp,
        fontWeight = FontWeight.Black,
        fontFamily = FontFamily.Monospace,
        letterSpacing = 0.5.sp,
        color = Color.White,
        style = androidx.compose.ui.text.TextStyle(
            brush = Brush.linearGradient(
                colors = listOf(Color(0xFFEAFBFF), Color(0xFF8FDFFF), Color.White, Color(0xFFB7E9FF)),
                start = Offset(phase, 0f),
                end = Offset(phase + 240f, 60f)
            )
        )
    )
}

@Composable
fun WinterIntro(onFinished: () -> Unit) {
    val transition = rememberInfiniteTransition(label = "introCube")
    val angle by transition.animateFloat(
        initialValue = 0f, targetValue = 360f,
        animationSpec = infiniteRepeatable(tween(2600, easing = LinearEasing), RepeatMode.Restart),
        label = "cubeRotation"
    )
    LaunchedEffect(Unit) { delay(3000); onFinished() }
    Box(Modifier.fillMaxSize().background(Color(0xFF050A0F)), contentAlignment = Alignment.Center) {
        WinterSnow(Modifier.fillMaxSize(), density = 0.85f)
        Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(16.dp)) {
            Canvas(Modifier.size(150.dp)) {
                val cx = size.width / 2f
                val cy = size.height / 2f
                val a = angle * PI.toFloat() / 180f
                val s = 42f
                val wobble = sin(a) * 9f
                val top = Path().apply {
                    moveTo(cx, cy - s - wobble); lineTo(cx + s, cy - s * 0.5f); lineTo(cx, cy + wobble); lineTo(cx - s, cy - s * 0.5f); close()
                }
                val left = Path().apply {
                    moveTo(cx - s, cy - s * 0.5f); lineTo(cx, cy + wobble); lineTo(cx, cy + s + wobble); lineTo(cx - s, cy + s * 0.5f); close()
                }
                val right = Path().apply {
                    moveTo(cx + s, cy - s * 0.5f); lineTo(cx, cy + wobble); lineTo(cx, cy + s + wobble); lineTo(cx + s, cy + s * 0.5f); close()
                }
                drawPath(top, Color(0xFFE8F7FF))
                drawPath(left, Color(0xFF7DB9D6))
                drawPath(right, Color(0xFFB8E5F8))
                drawPath(top, Color(0xFF3D718D), style = Stroke(2f))
                drawPath(left, Color(0xFF3D718D), style = Stroke(2f))
                drawPath(right, Color(0xFF3D718D), style = Stroke(2f))
                for (n in 1..2) {
                    val t = n / 3f
                    drawLine(Color(0xFF6D9EB5), Offset(cx - s + 2f, cy - s * 0.5f + t * s), Offset(cx - 2f, cy + t * s * 0.45f), 1.5f)
                    drawLine(Color(0xFF6D9EB5), Offset(cx + s - 2f, cy - s * 0.5f + t * s), Offset(cx + 2f, cy + t * s * 0.45f), 1.5f)
                }
            }
            Text("BL-Launcher", fontSize = 25.sp, fontWeight = FontWeight.Black, fontFamily = FontFamily.Monospace, color = Color(0xFFDDF5FF), letterSpacing = 1.sp)
            Text("ЗИМНИЙ РЕЖИМ", fontSize = 10.sp, color = Color(0xFF8FCDE8), letterSpacing = 3.sp)
        }
    }
}
