package com.israadev.nuxlauncher.ui.screens

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.DrawScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlin.math.PI
import kotlin.math.max
import kotlin.math.sin
import kotlin.random.Random

private data class BLWinterFlake(
    val x: Float,
    val phase: Float,
    val size: Float,
    val speed: Float,
    val drift: Float,
    val alpha: Float
)

/**
 * Native winter city scene for the Versions page.
 * The white sedan, buildings, street lamp, snow, reflections and headlights
 * are drawn at runtime with Compose Canvas; no still image/GIF/video is used.
 */
@Composable
internal fun BLWinterVersionsBackground(modifier: Modifier = Modifier) {
    var leftHeadlightOn by remember { mutableStateOf(true) }
    var rightHeadlightOn by remember { mutableStateOf(true) }

    // Separate intermittent electrical flickers, deliberately irregular rather than synchronized.
    LaunchedEffect(Unit) {
        while (isActive) {
            delay(4_600L)
            leftHeadlightOn = false
            delay(125L)
            leftHeadlightOn = true
            delay(75L)
            leftHeadlightOn = false
            delay(205L)
            leftHeadlightOn = true

            delay(1_250L)
            rightHeadlightOn = false
            delay(95L)
            rightHeadlightOn = true
            delay(105L)
            rightHeadlightOn = false
            delay(240L)
            rightHeadlightOn = true

            delay(2_900L)
            if (Random.nextFloat() > 0.45f) {
                leftHeadlightOn = false
                rightHeadlightOn = false
                delay(85L)
                leftHeadlightOn = true
                delay(65L)
                rightHeadlightOn = true
            }
        }
    }

    val transition = rememberInfiniteTransition(label = "bl_winter_scene")
    val snowProgress by transition.animateFloat(
        initialValue = 0f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 13_500, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "snowfall"
    )
    val lampPulse by transition.animateFloat(
        initialValue = 0.86f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 3_900, easing = LinearEasing),
            repeatMode = RepeatMode.Reverse
        ),
        label = "street_lamp"
    )

    val flakes = remember {
        val random = Random(260125)
        List(112) {
            BLWinterFlake(
                x = random.nextFloat(),
                phase = random.nextFloat(),
                size = 1.0f + random.nextFloat() * 3.2f,
                speed = 0.42f + random.nextFloat() * 0.95f,
                drift = 0.002f + random.nextFloat() * 0.013f,
                alpha = 0.30f + random.nextFloat() * 0.62f
            )
        }
    }

    Canvas(modifier = modifier) {
        val w = size.width
        val h = size.height
        if (w <= 0f || h <= 0f) return@Canvas

        // Blue-black night sky and snowy horizon.
        drawRect(
            brush = Brush.verticalGradient(
                colors = listOf(
                    Color(0xFF050A12),
                    Color(0xFF0B1824),
                    Color(0xFF1C303B),
                    Color(0xFF111D25)
                ),
                startY = 0f,
                endY = h
            ),
            size = size
        )

        // Distant city blocks, intentionally square-edged to echo the Minecraft reference.
        drawRect(Color(0xFF0A1119), Offset(0f, h * 0.18f), Size(w * 0.20f, h * 0.48f))
        drawRect(Color(0xFF101A22), Offset(w * 0.06f, h * 0.10f), Size(w * 0.14f, h * 0.54f))
        drawRect(Color(0xFF0A131C), Offset(w * 0.81f, h * 0.08f), Size(w * 0.19f, h * 0.60f))
        drawRect(Color(0xFF111D27), Offset(w * 0.88f, h * 0.02f), Size(w * 0.12f, h * 0.55f))
        drawRect(Color(0xFF15232D), Offset(w * 0.18f, h * 0.37f), Size(w * 0.11f, h * 0.25f))
        drawRect(Color(0xFF1B2A34), Offset(w * 0.72f, h * 0.32f), Size(w * 0.12f, h * 0.30f))

        // Tiny lit windows in the buildings.
        for (row in 0..4) {
            for (col in 0..2) {
                val xLeft = w * (0.025f + col * 0.045f)
                val y = h * (0.20f + row * 0.075f)
                drawRect(
                    Color(0xFF8DA8B7).copy(alpha = if ((row + col) % 3 == 0) 0.42f else 0.15f),
                    Offset(xLeft, y),
                    Size(w * 0.014f, h * 0.018f)
                )
                val xRight = w * (0.86f + col * 0.035f)
                drawRect(
                    Color(0xFF9BAEB7).copy(alpha = if ((row + col) % 2 == 0) 0.32f else 0.12f),
                    Offset(xRight, y - h * 0.12f),
                    Size(w * 0.012f, h * 0.016f)
                )
            }
        }

        // Shadowed spruce silhouettes and snow caps.
        drawWinterTree(w * 0.10f, h * 0.67f, h * 0.54f)
        drawWinterTree(w * 0.17f, h * 0.69f, h * 0.38f)
        drawWinterTree(w * 0.88f, h * 0.67f, h * 0.56f)
        drawWinterTree(w * 0.96f, h * 0.69f, h * 0.39f)
        drawWinterTree(w * 0.77f, h * 0.65f, h * 0.27f)

        // Street lamp with a soft cold pool of light.
        val lampCenter = Offset(w * 0.405f, h * 0.385f)
        drawCircle(
            brush = Brush.radialGradient(
                colors = listOf(
                    Color(0xFFB7D7E6).copy(alpha = 0.28f * lampPulse),
                    Color(0xFF80AFC5).copy(alpha = 0.12f * lampPulse),
                    Color.Transparent
                ),
                center = lampCenter,
                radius = w * 0.23f
            ),
            radius = w * 0.23f,
            center = lampCenter
        )
        drawRect(Color(0xFF283743), Offset(w * 0.402f, h * 0.405f), Size(w * 0.006f, h * 0.28f))
        drawRect(Color(0xFF344A57), Offset(w * 0.390f, h * 0.375f), Size(w * 0.029f, h * 0.027f))
        drawRect(
            Color(0xFFDDF4FF).copy(alpha = 0.92f * lampPulse),
            Offset(w * 0.394f, h * 0.377f),
            Size(w * 0.022f, h * 0.017f)
        )
        drawRect(Color(0xFF7694A2), Offset(w * 0.387f, h * 0.367f), Size(w * 0.035f, h * 0.008f))

        // Snow bank and road under the vehicle.
        drawRect(
            brush = Brush.verticalGradient(
                colors = listOf(Color(0xFF263B49), Color(0xFF111C26), Color(0xFF0A1017)),
                startY = h * 0.70f,
                endY = h
            ),
            topLeft = Offset(0f, h * 0.70f),
            size = Size(w, h * 0.30f)
        )
        drawRect(Color(0xFF9DAFBA).copy(alpha = 0.18f), Offset(0f, h * 0.73f), Size(w, h * 0.009f))
        drawRect(Color(0xFFCBD9E0).copy(alpha = 0.12f), Offset(w * 0.03f, h * 0.86f), Size(w * 0.22f, h * 0.012f))
        drawRect(Color(0xFFCBD9E0).copy(alpha = 0.10f), Offset(w * 0.73f, h * 0.89f), Size(w * 0.20f, h * 0.010f))

        drawWinterCar(leftHeadlightOn, rightHeadlightOn)

        // Falling snow is separated into slow distant flakes and larger foreground flakes.
        drawWinterSnow(flakes, snowProgress, w, h, foreground = false)
        drawWinterSnow(flakes, (snowProgress + 0.37f) % 1f, w, h, foreground = true)

        // A light accumulation line across the bottom gives the scene depth.
        drawRect(
            Color(0xFFDDEAF0).copy(alpha = 0.24f),
            Offset(0f, h * 0.965f),
            Size(w, h * 0.035f)
        )
    }
}

private fun DrawScope.drawWinterTree(x: Float, bottom: Float, height: Float) {
    val trunkWidth = height * 0.055f
    drawRect(Color(0xFF111B22), Offset(x - trunkWidth * 0.5f, bottom - height * 0.35f), Size(trunkWidth, height * 0.37f))

    val layers = listOf(0.35f, 0.53f, 0.70f, 0.86f)
    layers.forEachIndexed { index, level ->
        val halfWidth = height * (0.19f - index * 0.025f)
        val top = bottom - height * level
        val base = top + height * 0.31f
        val tree = Path().apply {
            moveTo(x, top)
            lineTo(x - halfWidth, base)
            lineTo(x + halfWidth, base)
            close()
        }
        drawPath(tree, color = Color(0xFF10202A).copy(alpha = 0.92f))
        drawRect(
            Color(0xFFB7C7CF).copy(alpha = 0.42f),
            Offset(x - halfWidth * 0.80f, top + height * 0.105f),
            Size(halfWidth * 1.60f, height * 0.035f)
        )
    }
}

private fun DrawScope.drawWinterCar(leftOn: Boolean, rightOn: Boolean) {
    val w = size.width
    val h = size.height

    // Soft shadow under the front-heavy sedan.
    drawOval(
        color = Color(0xFF02070B).copy(alpha = 0.72f),
        topLeft = Offset(w * 0.20f, h * 0.765f),
        size = Size(w * 0.59f, h * 0.085f)
    )

    // Four squared wheel/tire layers, partly covered by the body.
    val wheels = listOf(Offset(w * 0.365f, h * 0.752f), Offset(w * 0.635f, h * 0.758f))
    wheels.forEach { center ->
        drawCircle(Color(0xFF05080B), radius = h * 0.073f, center = center)
        drawCircle(Color(0xFF27343E), radius = h * 0.052f, center = center)
        drawCircle(Color(0xFF9AAAB5), radius = h * 0.031f, center = center)
        drawCircle(Color(0xFF35434D), radius = h * 0.015f, center = center)
        for (spoke in 0..7) {
            val a = (spoke / 8f) * (2f * PI.toFloat())
            val p1 = Offset(center.x + sin(a) * h * 0.015f, center.y + kotlin.math.cos(a) * h * 0.015f)
            val p2 = Offset(center.x + sin(a) * h * 0.043f, center.y + kotlin.math.cos(a) * h * 0.043f)
            drawLine(Color(0xFFB7C3CA), p1, p2, strokeWidth = max(1f, h * 0.004f))
        }
    }

    // Long light body, with an angular block-built front and rear.
    val body = Path().apply {
        moveTo(w * 0.205f, h * 0.715f)
        lineTo(w * 0.245f, h * 0.682f)
        lineTo(w * 0.335f, h * 0.654f)
        lineTo(w * 0.385f, h * 0.588f)
        lineTo(w * 0.555f, h * 0.586f)
        lineTo(w * 0.625f, h * 0.645f)
        lineTo(w * 0.724f, h * 0.667f)
        lineTo(w * 0.765f, h * 0.703f)
        lineTo(w * 0.770f, h * 0.755f)
        lineTo(w * 0.712f, h * 0.784f)
        lineTo(w * 0.274f, h * 0.785f)
        lineTo(w * 0.214f, h * 0.760f)
        close()
    }
    drawPath(
        body,
        brush = Brush.linearGradient(
            colors = listOf(Color(0xFFE8EFF3), Color(0xFFB9C8D1), Color(0xFF7F929F)),
            start = Offset(w * 0.31f, h * 0.60f),
            end = Offset(w * 0.68f, h * 0.80f)
        )
    )

    // Raised hood and front bumper make the front corner visible in perspective.
    val hood = Path().apply {
        moveTo(w * 0.565f, h * 0.654f)
        lineTo(w * 0.724f, h * 0.667f)
        lineTo(w * 0.765f, h * 0.703f)
        lineTo(w * 0.702f, h * 0.719f)
        lineTo(w * 0.600f, h * 0.697f)
        close()
    }
    drawPath(hood, color = Color(0xFFE9F0F4))
    drawRect(Color(0xFF8799A5).copy(alpha = 0.68f), Offset(w * 0.705f, h * 0.711f), Size(w * 0.064f, h * 0.010f))
    drawRect(Color(0xFFEEF4F6), Offset(w * 0.723f, h * 0.745f), Size(w * 0.044f, h * 0.017f))

    // Dark glass, windshield and side windows.
    val glass = Path().apply {
        moveTo(w * 0.371f, h * 0.644f)
        lineTo(w * 0.405f, h * 0.598f)
        lineTo(w * 0.542f, h * 0.598f)
        lineTo(w * 0.600f, h * 0.650f)
        close()
    }
    drawPath(glass, color = Color(0xFF101A23))
    drawPath(
        Path().apply {
            moveTo(w * 0.411f, h * 0.602f)
            lineTo(w * 0.474f, h * 0.602f)
            lineTo(w * 0.474f, h * 0.642f)
            lineTo(w * 0.377f, h * 0.642f)
            close()
        },
        color = Color(0xFF263C49)
    )
    drawPath(
        Path().apply {
            moveTo(w * 0.488f, h * 0.602f)
            lineTo(w * 0.538f, h * 0.602f)
            lineTo(w * 0.586f, h * 0.645f)
            lineTo(w * 0.488f, h * 0.643f)
            close()
        },
        color = Color(0xFF1A2C38)
    )
    drawRect(Color(0xFFDBE4E9).copy(alpha = 0.88f), Offset(w * 0.475f, h * 0.598f), Size(w * 0.008f, h * 0.052f))

    // Doors, handles and lower rocker panel.
    drawLine(Color(0xFF657783).copy(alpha = 0.7f), Offset(w * 0.475f, h * 0.653f), Offset(w * 0.468f, h * 0.774f), strokeWidth = h * 0.004f)
    drawLine(Color(0xFF71838E).copy(alpha = 0.75f), Offset(w * 0.620f, h * 0.658f), Offset(w * 0.609f, h * 0.776f), strokeWidth = h * 0.004f)
    drawRect(Color(0xFF546672), Offset(w * 0.495f, h * 0.676f), Size(w * 0.028f, h * 0.006f))
    drawRect(Color(0xFF546672), Offset(w * 0.638f, h * 0.682f), Size(w * 0.024f, h * 0.006f))
    drawRect(Color(0xFFEAF1F4).copy(alpha = 0.56f), Offset(w * 0.265f, h * 0.748f), Size(w * 0.40f, h * 0.012f))

    // Snow accumulated on roof, glass edge, hood and trunk.
    drawRect(Color(0xFFE7F0F4).copy(alpha = 0.96f), Offset(w * 0.386f, h * 0.580f), Size(w * 0.171f, h * 0.014f))
    drawRect(Color(0xFFCFDCE3).copy(alpha = 0.85f), Offset(w * 0.335f, h * 0.645f), Size(w * 0.052f, h * 0.012f))
    drawRect(Color(0xFFF1F6F8).copy(alpha = 0.85f), Offset(w * 0.610f, h * 0.650f), Size(w * 0.105f, h * 0.013f))
    drawRect(Color(0xFFDDE8EE).copy(alpha = 0.92f), Offset(w * 0.229f, h * 0.678f), Size(w * 0.095f, h * 0.014f))

    // Two headlamp beams and halos. The brief double blinks simulate a faulty contact.
    drawWinterHeadlight(
        center = Offset(w * 0.726f, h * 0.696f),
        size = h * 0.025f,
        isOn = leftOn,
        beamEnd = Offset(w * 0.97f, h * 0.635f)
    )
    drawWinterHeadlight(
        center = Offset(w * 0.754f, h * 0.739f),
        size = h * 0.027f,
        isOn = rightOn,
        beamEnd = Offset(w * 0.99f, h * 0.820f)
    )

    // Dark grille and lower intake.
    drawRect(Color(0xFF17232B), Offset(w * 0.751f, h * 0.706f), Size(w * 0.022f, h * 0.029f))
    drawRect(Color(0xFF0B1117), Offset(w * 0.742f, h * 0.754f), Size(w * 0.028f, h * 0.012f))
    drawRect(Color(0xFFCED8DE), Offset(w * 0.730f, h * 0.779f), Size(w * 0.040f, h * 0.006f))
}

private fun DrawScope.drawWinterHeadlight(
    center: Offset,
    size: Float,
    isOn: Boolean,
    beamEnd: Offset
) {
    val intensity = if (isOn) 1f else 0.10f
    val beam = Path().apply {
        moveTo(center.x, center.y)
        lineTo(beamEnd.x, beamEnd.y - size * 2.2f)
        lineTo(beamEnd.x, beamEnd.y + size * 2.2f)
        close()
    }
    drawPath(
        beam,
        color = Color(0xFFEAF7FF).copy(alpha = if (isOn) 0.13f else 0.012f)
    )
    drawCircle(
        brush = Brush.radialGradient(
            colors = listOf(
                Color(0xFFFFF8E9).copy(alpha = 0.72f * intensity),
                Color(0xFFEAF5FF).copy(alpha = 0.31f * intensity),
                Color.Transparent
            ),
            center = center,
            radius = size * 6.4f
        ),
        radius = size * 6.4f,
        center = center
    )
    drawRect(
        Color(0xFFFFF9E8).copy(alpha = 0.98f * intensity),
        Offset(center.x - size * 1.30f, center.y - size * 0.44f),
        Size(size * 2.60f, size * 0.88f)
    )
    drawRect(
        Color.White.copy(alpha = 0.92f * intensity),
        Offset(center.x - size * 0.72f, center.y - size * 0.20f),
        Size(size * 1.44f, size * 0.40f)
    )
}

private fun DrawScope.drawWinterSnow(
    flakes: List<BLWinterFlake>,
    progress: Float,
    width: Float,
    height: Float,
    foreground: Boolean
) {
    flakes.forEachIndexed { index, flake ->
        val t = (progress * flake.speed + flake.phase) % 1f
        val y = t * (height + flake.size * 5f) - flake.size * 2.5f
        val wind = sin((t * 2f * PI.toFloat()) + flake.phase * 4f)
        val x = flake.x * width + wind * width * flake.drift
        val scale = if (foreground) 1.65f else 0.72f
        val alpha = (flake.alpha * if (foreground) 0.76f else 0.44f).coerceIn(0f, 1f)
        val s = flake.size * scale
        val snowColor = Color(0xFFEAF4FA).copy(alpha = alpha)
        drawRect(snowColor, Offset(x, y), Size(s, s))
        if (foreground && index % 4 == 0) {
            drawRect(
                Color.White.copy(alpha = alpha * 0.56f),
                Offset(x - s * 0.7f, y + s * 0.36f),
                Size(s * 2.0f, max(1f, s * 0.17f))
            )
        }
    }
}
