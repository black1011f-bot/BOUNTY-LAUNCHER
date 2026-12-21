package com.bountygaming.launchermobile

import android.media.MediaPlayer
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateFloatAsState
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
import androidx.compose.ui.platform.LocalContext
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
    val transition = rememberInfiniteTransition(label = "particles")
    val phase by transition.animateFloat(
        initialValue = 0f, targetValue = 1f,
        animationSpec = infiniteRepeatable(tween(19000, easing = LinearEasing), RepeatMode.Restart),
        label = "particlePhase"
    )
    Canvas(modifier) {
        val count = (30 * density).toInt().coerceIn(10, 40)
        for (i in 0 until count) {
            val seed = i * 73.17f
            val x = ((seed * 17.31f) % size.width + size.width) % size.width
            val baseY = ((seed * 29.73f) % size.height + size.height) % size.height
            val y = (baseY + phase * (size.height + 24f)) % (size.height + 24f) - 12f
            val radius = 0.9f + (i % 4) * 0.45f
            drawCircle(Color(0x99D7E5F5), radius, Offset(x + sin(phase * 2f * PI.toFloat() + i) * 5f, y))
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
        text = "BOUNTY LAUNCHER",
        fontSize = 17.sp,
        fontWeight = FontWeight.Black,
        fontFamily = FontFamily.Monospace,
        letterSpacing = 0.4.sp,
        color = Color.White,
        style = androidx.compose.ui.text.TextStyle(
            brush = Brush.linearGradient(
                colors = listOf(Color(0xFFFFFFFF), Color(0xFFB7C7DA), Color.White, Color(0xFFE7EEF7)),
                start = Offset(phase, 0f),
                end = Offset(phase + 240f, 60f)
            )
        )
    )
}

@Composable
fun WinterIntro(onFinished: () -> Unit) {
    val context = LocalContext.current
    val transition = rememberInfiniteTransition(label = "intro3d")
    val angle by transition.animateFloat(
        initialValue = 0f,
        targetValue = (PI.toFloat() * 2f),
        animationSpec = infiniteRepeatable(tween(5200, easing = LinearEasing), RepeatMode.Restart),
        label = "cubeRotation"
    )
    val glow by transition.animateFloat(
        initialValue = 0.45f, targetValue = 1f,
        animationSpec = infiniteRepeatable(tween(1700, easing = FastOutSlowInEasing), RepeatMode.Reverse),
        label = "logoGlow"
    )
    var entered by remember { mutableStateOf(false) }
    val alpha by animateFloatAsState(if (entered) 1f else 0f, tween(650, easing = FastOutSlowInEasing), label = "introFade")

    DisposableEffect(Unit) {
        val player = MediaPlayer.create(context, R.raw.bl_intro)
        player?.setVolume(0.82f, 0.82f)
        player?.start()
        onDispose {
            try { player?.stop() } catch (_: Exception) {}
            player?.release()
        }
    }
    LaunchedEffect(Unit) {
        entered = true
        delay(5000)
        onFinished()
    }

    Box(Modifier.fillMaxSize().background(Color(0xFF05070A)), contentAlignment = Alignment.Center) {
        WinterSnow(Modifier.fillMaxSize(), density = 1f)
        Canvas(Modifier.fillMaxSize()) {
            val c = Offset(size.width / 2f, size.height / 2f)
            val radius = size.minDimension * 0.37f
            drawCircle(Color(0x226E849C), radius, c, style = Stroke(width = 1.2f))
            drawCircle(Color(0x1CFFFFFF), radius * 0.77f, c, style = Stroke(width = 1f))
            for (i in 0..4) {
                val a = angle + i * (PI.toFloat() * 2f / 5f)
                val point = Offset(c.x + cos(a) * radius, c.y + sin(a) * radius)
                drawCircle(Color(0x557A8FA8), 2.4f, point)
            }
        }
        Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(14.dp)) {
            Canvas(Modifier.size(190.dp)) {
                val cx = size.width / 2f
                val cy = size.height / 2f
                val unit = 51f
                val ax = angle * 0.72f + 0.48f
                val ay = angle
                val points = listOf(
                    floatArrayOf(-1f,-1f,-1f), floatArrayOf(1f,-1f,-1f),
                    floatArrayOf(1f,1f,-1f), floatArrayOf(-1f,1f,-1f),
                    floatArrayOf(-1f,-1f,1f), floatArrayOf(1f,-1f,1f),
                    floatArrayOf(1f,1f,1f), floatArrayOf(-1f,1f,1f)
                ).map { v ->
                    val x1 = v[0] * cos(ay) - v[2] * sin(ay)
                    val z1 = v[0] * sin(ay) + v[2] * cos(ay)
                    val y2 = v[1] * cos(ax) - z1 * sin(ax)
                    val z2 = v[1] * sin(ax) + z1 * cos(ax)
                    val perspective = 3.6f / (3.6f + z2 * 0.48f)
                    Offset(cx + x1 * unit * perspective, cy + y2 * unit * perspective)
                }
                val topFace = Path().apply { moveTo(points[4].x, points[4].y); lineTo(points[5].x, points[5].y); lineTo(points[6].x, points[6].y); lineTo(points[7].x, points[7].y); close() }
                val leftFace = Path().apply { moveTo(points[0].x, points[0].y); lineTo(points[4].x, points[4].y); lineTo(points[7].x, points[7].y); lineTo(points[3].x, points[3].y); close() }
                val frontFace = Path().apply { moveTo(points[0].x, points[0].y); lineTo(points[1].x, points[1].y); lineTo(points[5].x, points[5].y); lineTo(points[4].x, points[4].y); close() }
                drawPath(topFace, Color(0xFFE9EEF4))
                drawPath(leftFace, Color(0xFF7F8B99))
                drawPath(frontFace, Color(0xFFB7C1CE))
                val edge = Color.White.copy(alpha = glow)
                drawPath(topFace, edge, style = Stroke(width = 2.3f))
                drawPath(leftFace, edge, style = Stroke(width = 2.3f))
                drawPath(frontFace, edge, style = Stroke(width = 2.3f))
                for (i in 1..3) {
                    val t = i / 4f
                    drawLine(Color(0x55818E9E), Offset(points[4].x * (1-t) + points[7].x*t, points[4].y * (1-t) + points[7].y*t), Offset(points[5].x * (1-t) + points[6].x*t, points[5].y * (1-t) + points[6].y*t), 1.1f)
                }
            }
            Text("BOUNTY", color = Color.White, fontSize = 33.sp, fontWeight = FontWeight.Black, letterSpacing = 2.sp)
            Text("LAUNCHER", color = Color(0xFFD8E1EA), fontSize = 13.sp, fontWeight = FontWeight.Bold, letterSpacing = 6.sp)
            Spacer(Modifier.height(6.dp))
            Canvas(Modifier.width(172.dp).height(3.dp)) {
                drawRoundRect(Color(0xFF26313F), cornerRadius = androidx.compose.ui.geometry.CornerRadius(6f))
                drawRoundRect(Color(0xFFE8EEF5).copy(alpha = alpha), size = androidx.compose.ui.geometry.Size(size.width * alpha, size.height), cornerRadius = androidx.compose.ui.geometry.CornerRadius(6f))
            }
        }
    }
}
