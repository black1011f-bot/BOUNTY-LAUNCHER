package com.israadev.nuxlauncher.ui.screens

import android.os.SystemClock
import java.io.File
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.ArrowBack
import androidx.compose.material.icons.outlined.Mouse
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.Icon
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.input.pointer.PointerType
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.ui.i18n.Text
import com.israadev.nuxlauncher.core.aimlab.BLAimLabWorldGenerator
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlin.math.hypot
import kotlin.math.roundToInt
import kotlin.random.Random

private val AimBackground = Color(0xFF050505)
private val AimCard = Color(0xFF141414)
private val AimPanel = Color(0xFF292929)
private val AimLine = Color(0xFFBDBDBD)
private val AimText = Color(0xFFFFFFFF)
private val AimMuted = Color(0xFFBDBDBD)

private enum class AimMode { INFINITE, FIVE_MINUTES }

private data class AimGear(
    val id: String,
    val title: String,
    val firstVersion: String,
    val group: String
)

private val AimGearCatalog = listOf(
    // Weapons present from the user's requested baseline, Minecraft 1.12.0.
    AimGear("wood_sword", "Деревянный меч", "1.12.0", "weapon"),
    AimGear("stone_sword", "Каменный меч", "1.12.0", "weapon"),
    AimGear("iron_sword", "Железный меч", "1.12.0", "weapon"),
    AimGear("gold_sword", "Золотой меч", "1.12.0", "weapon"),
    AimGear("diamond_sword", "Алмазный меч", "1.12.0", "weapon"),
    AimGear("bow", "Лук", "1.12.0", "weapon"),
    AimGear("wood_axe", "Деревянный топор", "1.12.0", "weapon"),
    AimGear("stone_axe", "Каменный топор", "1.12.0", "weapon"),
    AimGear("iron_axe", "Железный топор", "1.12.0", "weapon"),
    AimGear("diamond_axe", "Алмазный топор", "1.12.0", "weapon"),
    AimGear("trident", "Трезубец", "1.13.0", "weapon"),
    AimGear("crossbow", "Арбалет", "1.14.0", "weapon"),
    AimGear("netherite_sword", "Незеритовый меч", "1.16.0", "weapon"),
    AimGear("netherite_axe", "Незеритовый топор", "1.16.0", "weapon"),
    AimGear("mace", "Булава", "1.21.0", "weapon"),
    AimGear("wind_charge", "Ветряной заряд", "1.21.0", "weapon"),

    AimGear("shield", "Щит", "1.12.0", "extra"),
    AimGear("ender_pearl", "Жемчуг Края", "1.12.0", "extra"),
    AimGear("snowball", "Снежок", "1.12.0", "extra"),
    AimGear("egg", "Яйцо", "1.12.0", "extra"),
    AimGear("fishing_rod", "Удочка", "1.12.0", "extra"),
    AimGear("firework_rocket", "Фейерверк", "1.12.0", "extra"),
    AimGear("totem", "Тотем бессмертия", "1.12.0", "extra"),
    AimGear("turtle_helmet", "Черепаший панцирь", "1.13.0", "extra"),
    AimGear("spyglass", "Подзорная труба", "1.17.0", "extra"),

    AimGear("leather_armor", "Кожаная броня", "1.12.0", "armor"),
    AimGear("chainmail_armor", "Кольчужная броня", "1.12.0", "armor"),
    AimGear("iron_armor", "Железная броня", "1.12.0", "armor"),
    AimGear("gold_armor", "Золотая броня", "1.12.0", "armor"),
    AimGear("diamond_armor", "Алмазная броня", "1.12.0", "armor"),
    AimGear("netherite_armor", "Незеритовая броня", "1.16.0", "armor"),
    AimGear("elytra", "Элитры", "1.12.0", "armor")
)

private val AimStageNames = listOf(
    "Flick — резкая наводка",
    "Tracking — сопровождение цели",
    "Precision — точность",
    "Speed — скорость кликов",
    "Mixed — смешанный этап"
)

private fun versionParts(raw: String): List<Int> =
    Regex("\\d+").findAll(raw).take(3).mapNotNull { it.value.toIntOrNull() }.toList()

private fun compareMinecraftVersions(first: String, second: String): Int {
    val a = versionParts(first)
    val b = versionParts(second)
    if (a.isEmpty() || b.isEmpty()) return 0
    for (i in 0 until 3) {
        val av = a.getOrElse(i) { 0 }
        val bv = b.getOrElse(i) { 0 }
        if (av != bv) return av.compareTo(bv)
    }
    return 0
}

private fun supportsAimVersion(version: String): Boolean =
    versionParts(version).size >= 2 && compareMinecraftVersions(version, "1.12.0") >= 0

private fun formatAimTime(seconds: Int): String {
    val safe = seconds.coerceAtLeast(0)
    return "%02d:%02d".format(safe / 60, safe % 60)
}

@Composable
fun BLAimLabScreen(
    onNavigateBack: () -> Unit,
    currentMinecraftVersion: String? = null,
    availableMinecraftVersions: List<String> = emptyList(),
    instanceGameDirectories: Map<String, File> = emptyMap(),
    playerUuid: String = "",
    playerName: String = "Player",
    onLaunchArena: (String, String) -> Unit = { _, _ -> },
    modifier: Modifier = Modifier
) {
    val versionOptions = remember(currentMinecraftVersion, availableMinecraftVersions) {
        (availableMinecraftVersions + listOfNotNull(currentMinecraftVersion))
            .distinct()
            .filter(::supportsAimVersion)
            .sortedWith { a, b -> compareMinecraftVersions(a, b) }
    }
    var selectedVersion by remember(currentMinecraftVersion, versionOptions) {
        mutableStateOf(currentMinecraftVersion?.takeIf { it in versionOptions } ?: versionOptions.lastOrNull().orEmpty())
    }
    val versionReady = selectedVersion.isNotBlank() && supportsAimVersion(selectedVersion)
    val weapons = remember(selectedVersion) {
        AimGearCatalog.filter { it.group == "weapon" && versionReady && compareMinecraftVersions(selectedVersion, it.firstVersion) >= 0 }
    }
    val extras = remember(selectedVersion) {
        AimGearCatalog.filter { it.group == "extra" && versionReady && compareMinecraftVersions(selectedVersion, it.firstVersion) >= 0 }
    }
    val armorOptions = remember(selectedVersion) {
        AimGearCatalog.filter { it.group == "armor" && versionReady && compareMinecraftVersions(selectedVersion, it.firstVersion) >= 0 }
    }

    var weaponId by remember { mutableStateOf("bow") }
    var extraId by remember { mutableStateOf("ender_pearl") }
    var armorId by remember { mutableStateOf("diamond_armor") }
    var versionMenuExpanded by remember { mutableStateOf(false) }
    var arenaBusy by remember { mutableStateOf(false) }
    var arenaStatus by remember { mutableStateOf("") }
    val coroutineScope = rememberCoroutineScope()
    LaunchedEffect(selectedVersion) {
        if (weapons.none { it.id == weaponId }) weaponId = weapons.firstOrNull()?.id.orEmpty()
        if (extras.none { it.id == extraId }) extraId = extras.firstOrNull()?.id.orEmpty()
        if (armorOptions.none { it.id == armorId }) armorId = armorOptions.firstOrNull()?.id.orEmpty()
    }
    val selectedWeapon = weapons.firstOrNull { it.id == weaponId } ?: weapons.firstOrNull()
    val selectedExtra = extras.firstOrNull { it.id == extraId } ?: extras.firstOrNull()
    val selectedArmor = armorOptions.firstOrNull { it.id == armorId } ?: armorOptions.firstOrNull()

    var mode by remember { mutableStateOf(AimMode.FIVE_MINUTES) }
    var running by remember { mutableStateOf(false) }
    var started by remember { mutableStateOf(false) }
    var finished by remember { mutableStateOf(false) }
    var elapsedSeconds by remember { mutableIntStateOf(0) }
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

    val stageIndex = if (mode == AimMode.FIVE_MINUTES) {
        (elapsedSeconds / 60).coerceIn(0, 4)
    } else {
        (elapsedSeconds / 60) % AimStageNames.size
    }
    val stageRadiusDp = when (stageIndex) {
        2 -> 17.dp
        3 -> 22.dp
        else -> 28.dp
    }
    val targetRadiusPx = with(LocalDensity.current) { stageRadiusDp.toPx() }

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
            val center = Offset(target.x * width, target.y * height)
            val distance = hypot(position.x - center.x, position.y - center.y)
            if (distance <= targetRadiusPx) hits += 1 else misses += 1
            reactionTotalMs += (SystemClock.elapsedRealtime() - targetSpawnTime).coerceAtLeast(0L)
            reactionSamples += 1
            target = Offset(
                Random.nextFloat().coerceIn(0.12f, 0.88f),
                Random.nextFloat().coerceIn(0.16f, 0.84f)
            )
            targetSpawnTime = SystemClock.elapsedRealtime()
        }
    }

    LaunchedEffect(running, roundId, mode) {
        if (running) {
            while (running) {
                delay(1_000L)
                elapsedSeconds += 1
                if (mode == AimMode.FIVE_MINUTES && elapsedSeconds >= 300) {
                    elapsedSeconds = 300
                    running = false
                    finished = true
                    break
                }
            }
        }
    }

    LaunchedEffect(running, roundId, stageIndex) {
        if (running && stageIndex == 1) {
            while (true) {
                target = Offset(
                    Random.nextFloat().coerceIn(0.10f, 0.90f),
                    Random.nextFloat().coerceIn(0.15f, 0.85f)
                )
                targetSpawnTime = SystemClock.elapsedRealtime()
                delay(520L)
            }
        }
    }

    val totalClicks = hits + misses
    val accuracy = if (totalClicks > 0) hits * 100 / totalClicks else 0
    val averageReaction = if (reactionSamples > 0) reactionTotalMs / reactionSamples else 0L
    val hitsPerMinute = if (elapsedSeconds > 0) hits * 60f / elapsedSeconds.toFloat() else 0f
    val speedScore = (hitsPerMinute / 3f).coerceIn(0f, 30f)
    val reactionScore = if (reactionSamples > 0) (30f - averageReaction.toFloat() / 15f).coerceIn(0f, 30f) else 0f
    val aimScore = if (totalClicks > 0) (accuracy * 0.4f + speedScore + reactionScore).roundToInt().coerceIn(0, 100) else 0
    val aimGrade = when {
        aimScore >= 90 -> "S — отличный результат"
        aimScore >= 80 -> "A — очень хорошо"
        aimScore >= 65 -> "B — хороший уровень"
        aimScore >= 50 -> "C — есть прогресс"
        else -> "D — стоит потренироваться"
    }
    val timerText = if (mode == AimMode.FIVE_MINUTES) {
        formatAimTime((300 - elapsedSeconds).coerceAtLeast(0))
    } else {
        "∞  " + formatAimTime(elapsedSeconds)
    }

    fun resetTraining() {
        elapsedSeconds = 0
        hits = 0
        misses = 0
        movementEvents = 0
        travelledPixels = 0f
        fastestPixelsPerSecond = 0f
        reactionTotalMs = 0L
        reactionSamples = 0
        target = Offset(0.5f, 0.5f)
        targetSpawnTime = SystemClock.elapsedRealtime()
        finished = false
        started = true
        roundId += 1
    }

    Column(
        modifier = modifier.fillMaxSize().background(AimBackground).padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Button(
                onClick = onNavigateBack,
                colors = ButtonDefaults.buttonColors(containerColor = AimCard, contentColor = AimText),
                shape = RoundedCornerShape(11.dp),
                contentPadding = PaddingValues(horizontal = 11.dp, vertical = 7.dp)
            ) {
                Icon(Icons.Outlined.ArrowBack, contentDescription = null, modifier = Modifier.size(16.dp))
                Spacer(Modifier.width(6.dp))
                Text("Назад", fontSize = 11.sp)
            }
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(1.dp)) {
                Text("BL-Aim Lab", color = AimText, fontSize = 22.sp, fontWeight = FontWeight.Bold)
                Text("Тренировка мыши · версия и предметы Minecraft", color = AimMuted, fontSize = 10.sp)
            }
            Box {
                AimChip(
                    label = if (selectedVersion.isBlank()) "Выбрать версию" else "Minecraft $selectedVersion",
                    selected = versionReady,
                    enabled = versionOptions.isNotEmpty(),
                    onClick = { versionMenuExpanded = true }
                )
                DropdownMenu(
                    expanded = versionMenuExpanded,
                    onDismissRequest = { versionMenuExpanded = false }
                ) {
                    versionOptions.forEach { version ->
                        DropdownMenuItem(
                            text = { Text(version, color = AimText, fontSize = 12.sp) },
                            onClick = {
                                selectedVersion = version
                                versionMenuExpanded = false
                            }
                        )
                    }
                }
            }
        }

        Row(
            modifier = Modifier.weight(1f).fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Column(
                modifier = Modifier.weight(1f).fillMaxHeight(),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                    AimChip(
                        label = "5 МИН · 5 ЭТАПОВ",
                        selected = mode == AimMode.FIVE_MINUTES,
                        enabled = !running,
                        onClick = { mode = AimMode.FIVE_MINUTES; started = false; finished = false; elapsedSeconds = 0 }
                    )
                    AimChip(
                        label = "БЕСКОНЕЧНО",
                        selected = mode == AimMode.INFINITE,
                        enabled = !running,
                        onClick = { mode = AimMode.INFINITE; started = false; finished = false; elapsedSeconds = 0 }
                    )
                    Spacer(Modifier.weight(1f))
                    Text(
                        "ЭТАП ${stageIndex + 1}/${AimStageNames.size} · ${AimStageNames[stageIndex]}",
                        color = AimMuted,
                        fontSize = 9.sp,
                        modifier = Modifier.align(Alignment.CenterVertically)
                    )
                }

                Box(
                    modifier = Modifier.weight(1f).fillMaxWidth()
                        .clip(RoundedCornerShape(18.dp))
                        .background(AimCard)
                        .border(1.dp, AimLine.copy(alpha = 0.24f), RoundedCornerShape(18.dp))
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
                                        val primaryPressed = mouseChange.pressed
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
                            drawLine(AimLine.copy(alpha = 0.09f), Offset(x, 0f), Offset(x, size.height), 1f)
                            x += spacing
                        }
                        var y = 0f
                        while (y <= size.height) {
                            drawLine(AimLine.copy(alpha = 0.09f), Offset(0f, y), Offset(size.width, y), 1f)
                            y += spacing
                        }
                        val center = Offset(size.width * target.x, size.height * target.y)
                        drawCircle(Color.White.copy(alpha = 0.11f), radius = stageRadiusDp.toPx() * 1.65f, center = center)
                        drawCircle(Color.White, radius = targetRadiusPx, center = center)
                        drawCircle(AimBackground, radius = targetRadiusPx * 0.73f, center = center)
                        drawCircle(Color.White, radius = targetRadiusPx * 0.25f, center = center)
                        drawLine(Color.White, Offset(center.x - 42.dp.toPx(), center.y), Offset(center.x - targetRadiusPx - 5.dp.toPx(), center.y), 2.dp.toPx())
                        drawLine(Color.White, Offset(center.x + targetRadiusPx + 5.dp.toPx(), center.y), Offset(center.x + 42.dp.toPx(), center.y), 2.dp.toPx())
                        drawLine(Color.White, Offset(center.x, center.y - 42.dp.toPx()), Offset(center.x, center.y - targetRadiusPx - 5.dp.toPx()), 2.dp.toPx())
                        drawLine(Color.White, Offset(center.x, center.y + targetRadiusPx + 5.dp.toPx()), Offset(center.x, center.y + 42.dp.toPx()), 2.dp.toPx())
                    }
                    Column(
                        Modifier.align(Alignment.TopStart).padding(12.dp),
                        verticalArrangement = Arrangement.spacedBy(2.dp)
                    ) {
                        Text("ПОЛЕ НАВЕДЕНИЯ", color = AimMuted, fontSize = 9.sp)
                        Text(
                            when {
                                finished -> "Тест завершён — смотри результат справа"
                                running -> if (stageIndex == 1) "Следи за движущейся целью" else "Наводись на мишень физической мышью"
                                started -> "Пауза — нажми «Продолжить»"
                                else -> "Нажми «Начать», чтобы запустить тренировку"
                            },
                            color = AimText,
                            fontSize = 11.sp
                        )
                    }
                    Text(
                        timerText,
                        color = AimText,
                        fontSize = 14.sp,
                        fontWeight = FontWeight.Bold,
                        modifier = Modifier.align(Alignment.TopEnd).padding(12.dp)
                    )
                }
            }

            Column(
                modifier = Modifier.widthIn(min = 224.dp, max = 278.dp).fillMaxHeight()
                    .verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(7.dp)
            ) {
                Text("ОРУЖИЕ", color = AimMuted, fontSize = 9.sp, fontWeight = FontWeight.Bold)
                GearChoices(
                    options = weapons,
                    selectedId = selectedWeapon?.id,
                    onSelect = { weaponId = it }
                )
                Text("ДОПОЛНИТЕЛЬНЫЙ ПРЕДМЕТ", color = AimMuted, fontSize = 9.sp, fontWeight = FontWeight.Bold)
                GearChoices(
                    options = extras,
                    selectedId = selectedExtra?.id,
                    onSelect = { extraId = it }
                )
                Text("ЭКИПИРОВКА", color = AimMuted, fontSize = 9.sp, fontWeight = FontWeight.Bold)
                GearChoices(
                    options = armorOptions,
                    selectedId = selectedArmor?.id,
                    onSelect = { armorId = it }
                )

                DividerLine()
                Text("СТАТИСТИКА", color = AimMuted, fontSize = 9.sp, fontWeight = FontWeight.Bold)
                Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                    Box(Modifier.weight(1f)) { MetricCard("ПОПАДАНИЯ", hits.toString()) }
                    Box(Modifier.weight(1f)) { MetricCard("ПРОМАХИ", misses.toString()) }
                }
                Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                    Box(Modifier.weight(1f)) { MetricCard("ТОЧНОСТЬ", "$accuracy%") }
                    Box(Modifier.weight(1f)) { MetricCard("РЕАКЦИЯ", if (reactionSamples > 0) "${averageReaction} мс" else "—") }
                }
                MetricCard("ПУТЬ МЫШИ", "${travelledPixels.toInt()} px")
                MetricCard("МАКС. СКОРОСТЬ", "${fastestPixelsPerSecond.toInt()} px/с")

                if (finished) {
                    MetricCard("ОЦЕНКА НАВЕДЕНИЯ", "$aimScore/100")
                    Text(aimGrade, color = AimText, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                    Text(
                        "Оценка складывается из точности, скорости попаданий и реакции. Это результат тренировки, а не лабораторный замер качества сенсора мыши.",
                        color = AimMuted,
                        fontSize = 8.sp
                    )
                }

                Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                    Button(
                        onClick = {
                            if (!started || finished) resetTraining()
                            running = true
                        },
                        modifier = Modifier.weight(1f),
                        colors = ButtonDefaults.buttonColors(containerColor = Color.White, contentColor = Color.Black),
                        shape = RoundedCornerShape(11.dp),
                        contentPadding = PaddingValues(horizontal = 8.dp, vertical = 8.dp),
                        enabled = versionReady && !running
                    ) {
                        Text(
                            when {
                                finished -> "Повторить"
                                started -> "Продолжить"
                                else -> "Начать"
                            },
                            fontSize = 10.sp,
                            fontWeight = FontWeight.Bold
                        )
                    }
                    if (running) {
                        Button(
                            onClick = { running = false },
                            modifier = Modifier.weight(1f),
                            colors = ButtonDefaults.buttonColors(containerColor = AimPanel, contentColor = AimText),
                            shape = RoundedCornerShape(11.dp),
                            contentPadding = PaddingValues(horizontal = 8.dp, vertical = 8.dp)
                        ) { Text("Пауза", fontSize = 10.sp) }
                    } else if (started && !finished) {
                        Button(
                            onClick = { running = false; finished = true },
                            modifier = Modifier.weight(1f),
                            colors = ButtonDefaults.buttonColors(containerColor = AimPanel, contentColor = AimText),
                            shape = RoundedCornerShape(11.dp),
                            contentPadding = PaddingValues(horizontal = 8.dp, vertical = 8.dp)
                        ) { Text("Стоп", fontSize = 10.sp) }
                    }
                }

                Text(
                    if (mode == AimMode.FIVE_MINUTES) "5 минут: пять последовательных этапов по 60 секунд." else "Бесконечный режим: можно тренироваться сколько угодно, ставить на паузу и завершать вручную.",
                    color = AimMuted,
                    fontSize = 8.sp
                )

                DividerLine()
                Text("МИР MINECRAFT", color = AimMuted, fontSize = 9.sp, fontWeight = FontWeight.Bold)
                Text(
                    "Создаст локальную блочную арену и положит выбранные предметы в инвентарь игрока для выбранной версии.",
                    color = AimMuted,
                    fontSize = 8.sp
                )
                Button(
                    onClick = {
                        val gameDirectory = instanceGameDirectories[selectedVersion] ?: return@Button
                        arenaBusy = true
                        arenaStatus = "Генерирую мир и подготавливаю инвентарь..."
                        coroutineScope.launch {
                            val result = runCatching {
                                withContext(Dispatchers.IO) {
                                    BLAimLabWorldGenerator.createOrUpdate(
                                        gameDirectory = gameDirectory,
                                        minecraftVersion = selectedVersion,
                                        playerUuid = playerUuid,
                                        playerName = playerName,
                                        weaponId = selectedWeapon?.id ?: weaponId,
                                        extraId = selectedExtra?.id ?: extraId,
                                        armorId = selectedArmor?.id ?: armorId
                                    )
                                }
                            }
                            arenaBusy = false
                            result.onSuccess { arena ->
                                arenaStatus = if (arena.created) {
                                    "Арена создана. Подготавливаю Minecraft..."
                                } else {
                                    "Арена найдена, выбранное снаряжение обновлено."
                                }
                                onLaunchArena(arena.directory.name, selectedVersion)
                            }.onFailure { error ->
                                arenaStatus = "Ошибка арены: ${error.localizedMessage ?: error.javaClass.simpleName}"
                            }
                        }
                    },
                    modifier = Modifier.fillMaxWidth(),
                    enabled = versionReady && !arenaBusy &&
                        instanceGameDirectories.containsKey(selectedVersion) && playerUuid.isNotBlank(),
                    colors = ButtonDefaults.buttonColors(
                        containerColor = Color.White,
                        contentColor = Color(0xFF050505),
                        disabledContainerColor = AimPanel,
                        disabledContentColor = AimMuted
                    ),
                    shape = RoundedCornerShape(11.dp),
                    contentPadding = PaddingValues(horizontal = 8.dp, vertical = 9.dp)
                ) {
                    Text(
                        if (arenaBusy) "Создание арены..." else "Создать и запустить",
                        fontSize = 10.sp,
                        fontWeight = FontWeight.Bold
                    )
                }
                if (arenaStatus.isNotBlank()) {
                    Text(arenaStatus, color = AimText, fontSize = 8.sp)
                }
            }
        }

        Row(
            modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp))
                .background(AimPanel).padding(horizontal = 10.dp, vertical = 8.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            Icon(Icons.Outlined.Mouse, contentDescription = null, tint = AimText, modifier = Modifier.size(16.dp))
            Text(
                if (versionReady) {
                    "Набор предметов и арена соответствуют Minecraft $selectedVersion. Мир сохраняется локально в saves/BOUNTY_AIM_LAB; для 1.20+ открывается напрямую, для 1.12–1.19 его нужно выбрать в «Одиночной игре»."
                } else {
                    "Для Aim Lab выбери установленный экземпляр Minecraft версии 1.12.0 или новее. Версии ниже 1.12 не поддерживаются."
                },
                color = AimMuted,
                fontSize = 8.sp
            )
        }
    }
}

@Composable
private fun GearChoices(
    options: List<AimGear>,
    selectedId: String?,
    onSelect: (String) -> Unit
) {
    if (options.isEmpty()) {
        Text("Нет доступных предметов для этой версии", color = AimMuted, fontSize = 9.sp)
        return
    }
    Row(
        modifier = Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
        horizontalArrangement = Arrangement.spacedBy(5.dp)
    ) {
        options.forEach { option ->
            AimChip(
                label = option.title,
                selected = option.id == selectedId,
                onClick = { onSelect(option.id) }
            )
        }
    }
}

@Composable
private fun AimChip(
    label: String,
    selected: Boolean,
    enabled: Boolean = true,
    onClick: () -> Unit
) {
    Box(
        modifier = Modifier
            .clip(RoundedCornerShape(10.dp))
            .background(if (selected) Color.White else AimPanel)
            .border(1.dp, AimLine.copy(alpha = if (selected) 0.85f else 0.25f), RoundedCornerShape(10.dp))
            .clickable(enabled = enabled, onClick = onClick)
            .padding(horizontal = 9.dp, vertical = 7.dp),
        contentAlignment = Alignment.Center
    ) {
        Text(
            label,
            color = if (selected) Color(0xFF050505) else if (enabled) AimText else AimMuted.copy(alpha = 0.45f),
            fontSize = 9.sp,
            fontWeight = if (selected) FontWeight.Bold else FontWeight.Normal,
            maxLines = 1
        )
    }
}

@Composable
private fun DividerLine() {
    Box(
        Modifier.fillMaxWidth().height(1.dp).background(AimLine.copy(alpha = 0.22f))
    )
}

@Composable
private fun MetricCard(label: String, value: String) {
    Column(
        modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp))
            .background(AimCard)
            .border(1.dp, AimLine.copy(alpha = 0.18f), RoundedCornerShape(12.dp))
            .padding(horizontal = 9.dp, vertical = 7.dp),
        verticalArrangement = Arrangement.spacedBy(3.dp)
    ) {
        Text(label, color = AimMuted, fontSize = 8.sp)
        Text(value, color = AimText, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
    }
}
