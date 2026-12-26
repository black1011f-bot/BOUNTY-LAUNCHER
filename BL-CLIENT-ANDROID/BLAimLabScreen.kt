package com.israadev.nuxlauncher.ui.screens

import android.os.SystemClock
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.ArrowBack
import androidx.compose.material.icons.outlined.Mouse
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.input.pointer.PointerType
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import kotlin.math.hypot
import kotlin.random.Random

private val AimBackground = Color(0xFF050505)
private val AimCard = Color(0xFF141414)
private val AimPanel = Color(0xFF292929)
private val AimLine = Color(0xFFBDBDBD)
private val AimText = Color.White
private val AimMuted = Color(0xFFBDBDBD)

@Composable
fun BLAimLabScreen(
    onNavigateBack: () -> Unit,
    modifier: Modifier = Modifier
) {
    var running by remember { mutableStateOf(false) }
    var secondsLeft by remember { mutableIntStateOf(30) }
    var roundId by remember { mutableIntStateOf(0) }
    var hits by remember { mutableIntStateOf(0) }
    var misses by remember { mutableIntStateOf(0) }
    var movementEvents by remember { mutableIntStateOf(0) }
    var travelledPixels by remember { mutableFloatStateOf(0f) }
    var fastestPixelsPerSecond by remember { mutableFloatStateOf(0f) }
    var reactionTotalMs by remember { mutableLongStateOf(0L) }
    var reactionSamples by remember { mutableIntStateOf(0) }
    var target by remember { mutableStateOf(Offset(0.5f, 0.5f)) }
    var targetSpawnTime by remember { mutableLongStateOf(SystemClock.elapsedRealtime()) }
    val targetRadiusPx = with(LocalDensity.current) { 28.dp.toPx() }

    val latestMouseMove by rememberUpdatedState<(Float, Long) -> Unit> { distance, elapsedMs ->
        if (running && distance > 0.5f) {
            movementEvents += 1
            travelledPixels += distance
            val speed = if (elapsedMs > 0L) distance * 1000f / elapsedMs.toFloat() else 0f
            if (speed > fastestPixelsPerSecond) fastestPixelsPerSecond = speed
        }
    }
    val latestMouseClick by rememberUpdatedState<(Offset, Float, Float) -> Unit> { position, width, height ->
        if (running && width > 0f && height > 0f) {
            val distance = hypot(position.x - target.x * width, position.y - target.y * height)
            if (distance <= targetRadiusPx) hits += 1 else misses += 1
            reactionTotalMs += (SystemClock.elapsedRealtime() - targetSpawnTime).coerceAtLeast(0L)
            reactionSamples += 1
            target = Offset(
                Random.nextFloat().coerceIn(0.12f, 0.88f),
                Random.nextFloat().coerceIn(0.14f, 0.86f)
            )
            targetSpawnTime = SystemClock.elapsedRealtime()
        }
    }

    LaunchedEffect(running, roundId) {
        if (running) {
            while (secondsLeft > 0) {
                delay(1_000L)
                secondsLeft = (secondsLeft - 1).coerceAtLeast(0)
            }
            running = false
        }
    }

    val totalClicks = hits + misses
    val accuracy = if (totalClicks == 0) 0 else hits * 100 / totalClicks
    val averageReaction = if (reactionSamples > 0) reactionTotalMs / reactionSamples else 0L

    Column(
        modifier = modifier.fillMaxSize().background(AimBackground).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Button(
                onClick = onNavigateBack,
                colors = ButtonDefaults.buttonColors(containerColor = AimCard, contentColor = AimText),
                shape = RoundedCornerShape(11.dp)
            ) {
                Icon(Icons.Outlined.ArrowBack, contentDescription = null, modifier = Modifier.size(16.dp))
                Spacer(Modifier.width(6.dp))
                Text("Назад", fontSize = 11.sp)
            }
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(1.dp)) {
                Text("BL-Aim Lab", color = AimText, fontSize = 22.sp)
                Text("Тест физической мыши и точности наведения", color = AimMuted, fontSize = 10.sp)
            }
            Text(if (running) "ИДЁТ ТЕСТ" else "ЛОКАЛЬНЫЙ РЕЖИМ", color = AimText, fontSize = 9.sp)
        }

        Row(
            modifier = Modifier.weight(1f).fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Box(
                modifier = Modifier.weight(1f).fillMaxHeight()
                    .clip(RoundedCornerShape(18.dp))
                    .background(AimCard)
                    .border(1.dp, AimLine.copy(alpha = 0.22f), RoundedCornerShape(18.dp))
                    .pointerInput(Unit) {
                        var previousPosition: Offset? = null
                        var previousTime = 0L
                        var previousPrimaryPressed = false
                        awaitPointerEventScope {
                            while (true) {
                                val event = awaitPointerEvent()
                                val mouseChange = event.changes.firstOrNull { it.type == PointerType.Mouse }
                                if (mouseChange != null) {
                                    val now = SystemClock.elapsedRealtime()
                                    val current = mouseChange.position
                                    val previous = previousPosition
                                    if (previous != null) {
                                        val distance = hypot(current.x - previous.x, current.y - previous.y)
                                        latestMouseMove(distance, (now - previousTime).coerceAtLeast(1L))
                                    }
                                    previousPosition = current
                                    previousTime = now
                                    val primaryPressed = event.buttons.isPrimaryPressed
                                    if (primaryPressed && !previousPrimaryPressed) {
                                        latestMouseClick(current, size.width.toFloat(), size.height.toFloat())
                                    }
                                    previousPrimaryPressed = primaryPressed
                                }
                            }
                        }
                    }
            ) {
                Canvas(Modifier.fillMaxSize()) {
                    val spacing = 34.dp.toPx()
                    var x = 0f
                    while (x <= size.width) {
                        drawLine(AimLine.copy(alpha = 0.10f), Offset(x, 0f), Offset(x, size.height), 1f)
                        x += spacing
                    }
                    var y = 0f
                    while (y <= size.height) {
                        drawLine(AimLine.copy(alpha = 0.10f), Offset(0f, y), Offset(size.width, y), 1f)
                        y += spacing
                    }
                    val center = Offset(size.width * target.x, size.height * target.y)
                    drawCircle(Color.White.copy(alpha = 0.10f), radius = 43.dp.toPx(), center = center)
                    drawCircle(Color.White, radius = 28.dp.toPx(), center = center)
                    drawCircle(AimBackground, radius = 21.dp.toPx(), center = center)
                    drawCircle(Color.White, radius = 7.dp.toPx(), center = center)
                    drawLine(Color.White, Offset(center.x - 39.dp.toPx(), center.y), Offset(center.x - 25.dp.toPx(), center.y), 2.dp.toPx())
                    drawLine(Color.White, Offset(center.x + 25.dp.toPx(), center.y), Offset(center.x + 39.dp.toPx(), center.y), 2.dp.toPx())
                    drawLine(Color.White, Offset(center.x, center.y - 39.dp.toPx()), Offset(center.x, center.y - 25.dp.toPx()), 2.dp.toPx())
                    drawLine(Color.White, Offset(center.x, center.y + 25.dp.toPx()), Offset(center.x, center.y + 39.dp.toPx()), 2.dp.toPx())
                }
                Column(
                    Modifier.align(Alignment.TopStart).padding(12.dp),
                    verticalArrangement = Arrangement.spacedBy(2.dp)
                ) {
                    Text("ПОЛЕ НАВЕДЕНИЯ", color = AimMuted, fontSize = 9.sp)
                    Text(
                        if (running) "Кликай по белой мишени мышью" else "Нажми «Начать тест»",
                        color = AimText,
                        fontSize = 11.sp
                    )
                }
            }

            Column(
                modifier = Modifier.widthIn(min = 190.dp, max = 238.dp).fillMaxHeight().verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                MetricCard("ВРЕМЯ", if (running) secondsLeft.toString() + "с" else if (secondsLeft == 0) "00с" else "30с")
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Box(Modifier.weight(1f)) { MetricCard("ПОПАДАНИЯ", hits.toString()) }
                    Box(Modifier.weight(1f)) { MetricCard("ПРОМАХИ", misses.toString()) }
                }
                MetricCard("ТОЧНОСТЬ", accuracy.toString() + "%")
                MetricCard("СРЕДНЯЯ РЕАКЦИЯ", if (reactionSamples > 0) averageReaction.toString() + " мс" else "—")
                MetricCard("ПУТЬ МЫШИ", travelledPixels.toInt().toString() + " px")
                MetricCard("СОБЫТИЯ ДВИЖЕНИЯ", movementEvents.toString())
                MetricCard("МАКС. СКОРОСТЬ", fastestPixelsPerSecond.toInt().toString() + " px/с")

                Spacer(Modifier.height(4.dp))
                Button(
                    onClick = {
                        if (running) {
                            running = false
                        } else {
                            hits = 0
                            misses = 0
                            movementEvents = 0
                            travelledPixels = 0f
                            fastestPixelsPerSecond = 0f
                            reactionTotalMs = 0L
                            reactionSamples = 0
                            secondsLeft = 30
                            target = Offset(0.5f, 0.5f)
                            targetSpawnTime = SystemClock.elapsedRealtime()
                            roundId += 1
                            running = true
                        }
                    },
                    modifier = Modifier.fillMaxWidth(),
                    colors = ButtonDefaults.buttonColors(containerColor = Color.White, contentColor = Color.Black),
                    shape = RoundedCornerShape(12.dp)
                ) {
                    Text(if (running) "Завершить" else "Начать тест", fontSize = 11.sp)
                }
                Text(
                    "Измерения работают при движении физической мыши над полем теста.",
                    color = AimMuted,
                    fontSize = 9.sp
                )
            }
        }

        Row(
            modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp))
                .background(AimPanel).padding(10.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            Icon(Icons.Outlined.Mouse, contentDescription = null, tint = AimText, modifier = Modifier.size(17.dp))
            Text(
                "Это встроенный локальный тест мыши. Генератор блочной Minecraft-арены и автоматический запуск одиночного мира пока не подключены.",
                color = AimMuted,
                fontSize = 9.sp
            )
        }
    }
}

@Composable
private fun MetricCard(label: String, value: String) {
    Column(
        modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp))
            .background(AimCard)
            .border(1.dp, AimLine.copy(alpha = 0.18f), RoundedCornerShape(12.dp))
            .padding(horizontal = 10.dp, vertical = 8.dp),
        verticalArrangement = Arrangement.spacedBy(3.dp)
    ) {
        Text(label, color = AimMuted, fontSize = 8.sp)
        Text(value, color = AimText, fontSize = 16.sp)
    }
}
