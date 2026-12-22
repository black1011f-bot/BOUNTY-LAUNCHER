package com.israadev.nuxlauncher.ui.screens

import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.OutlinedButton
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathOperation
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.RoundRect
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.unit.dp
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.unit.sp
import androidx.compose.ui.text.font.FontWeight

internal data class BLGuideStep(
    val target: String,
    val title: String,
    val message: String
)

internal class BLGuideController(
    private val onFinished: () -> Unit
) {
    var visible by mutableStateOf(false)
        private set
    var index by mutableIntStateOf(0)
        private set
    val targets = mutableStateMapOf<String, Rect>()

    val steps = listOf(
        BLGuideStep("version", "ТВОЯ СБОРКА", "Здесь выбирается активная версия Minecraft. Нажми на карточку, чтобы переключить сборку или открыть её параметры."),
        BLGuideStep("play", "ЗАПУСК И УСТАНОВКА", "Кнопка сама определит, чего не хватает: загрузит игровые файлы и Java, а затем запустит Minecraft."),
        BLGuideStep("create", "НОВАЯ СБОРКА", "Создай отдельную конфигурацию Minecraft. Можно выбрать Vanilla, Fabric, Forge или NeoForge."),
        BLGuideStep("profile", "ТВОЙ ПЕРСОНАЖ", "Здесь отображается 3D-модель скина. Проведи пальцем влево или вправо по модели, чтобы осмотреть её на 360 градусов."),
        BLGuideStep("mods", "МОДЫ И КОНТЕНТ", "Открывай каталог и устанавливай моды, карты, ресурс-паки, шейдеры и готовые модпаки."),
        BLGuideStep("controls", "УПРАВЛЕНИЕ", "Настраивай расположение сенсорных кнопок, их размер и прозрачность. Можно менять раскладку под себя."),
        BLGuideStep("settings", "НАСТРОЙКИ", "Здесь находятся графика, память Java, производительность, язык и остальные параметры клиента.")
    )

    fun start() {
        index = 0
        visible = true
    }

    fun capture(id: String, rect: Rect) {
        if (targets[id] != rect) targets[id] = rect
    }

    fun next() {
        if (index >= steps.lastIndex) finish()
        else index++
    }

    fun back() {
        if (index > 0) index--
        else finish()
    }

    fun skip() = finish()

    private fun finish() {
        visible = false
        onFinished()
    }
}

internal val LocalBLGuideController = staticCompositionLocalOf<BLGuideController?> { null }

@Composable
internal fun BLSpotlightGuideOverlay(controller: BLGuideController) {
    if (!controller.visible) return

    val current = controller.steps[controller.index]
    val target = controller.targets[current.target]
    BackHandler(enabled = true) { controller.back() }

    BoxWithConstraints(Modifier.fillMaxSize()) {
        val h = maxHeight
        val density = LocalDensity.current
        val targetIsLow = target?.center?.y?.let { px ->
            with(density) { px.toDp() > h * 0.55f }
        } ?: true

        Canvas(
            modifier = Modifier.fillMaxSize().pointerInput(controller.index) {
                detectTapGestures(onTap = { })
            }
        ) {
            val padding = 10.dp.toPx()
            val hole = target?.let {
                Rect(
                    left = (it.left - padding).coerceAtLeast(6.dp.toPx()),
                    top = (it.top - padding).coerceAtLeast(6.dp.toPx()),
                    right = (it.right + padding).coerceAtMost(size.width - 6.dp.toPx()),
                    bottom = (it.bottom + padding).coerceAtMost(size.height - 6.dp.toPx())
                )
            } ?: Rect(
                left = size.width * 0.22f,
                top = size.height * 0.32f,
                right = size.width * 0.78f,
                bottom = size.height * 0.62f
            )

            val full = Path().apply {
                addRect(Rect(0f, 0f, size.width, size.height))
            }
            val cutout = Path().apply {
                addRoundRect(RoundRect(hole, CornerRadius(18.dp.toPx())))
            }
            val scrim = Path.combine(PathOperation.Difference, full, cutout)
            drawPath(scrim, Color(0xE807090D))
            drawRoundRect(
                color = Color.White.copy(alpha = 0.13f),
                topLeft = androidx.compose.ui.geometry.Offset(hole.left, hole.top),
                size = androidx.compose.ui.geometry.Size(hole.width, hole.height),
                cornerRadius = CornerRadius(20.dp.toPx()),
                style = Stroke(width = 10.dp.toPx())
            )
            drawRoundRect(
                color = Color.White,
                topLeft = androidx.compose.ui.geometry.Offset(hole.left, hole.top),
                size = androidx.compose.ui.geometry.Size(hole.width, hole.height),
                cornerRadius = CornerRadius(18.dp.toPx()),
                style = Stroke(width = 1.7.dp.toPx())
            )
        }

        Column(
            modifier = Modifier
                .align(if (targetIsLow) Alignment.TopCenter else Alignment.BottomCenter)
                .padding(horizontal = 16.dp, vertical = 13.dp)
                .fillMaxWidth(0.88f)
                .clip(RoundedCornerShape(20.dp))
                .background(Color(0xFF11151B))
                .border(1.dp, Color.White.copy(alpha = 0.24f), RoundedCornerShape(20.dp))
                .padding(horizontal = 16.dp, vertical = 13.dp),
            verticalArrangement = Arrangement.spacedBy(7.dp)
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    "ЗНАКОМСТВО С BL-CLIENT",
                    modifier = Modifier.weight(1f),
                    color = Color(0xFF9FA7B2),
                    fontSize = 8.sp,
                    fontWeight = FontWeight.Bold,
                    letterSpacing = 1.4.sp
                )
                Text(
                    "${controller.index + 1} / ${controller.steps.size}",
                    color = Color.White.copy(alpha = 0.72f),
                    fontSize = 10.sp,
                    fontWeight = FontWeight.Bold
                )
            }
            Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                controller.steps.indices.forEach { i ->
                    Box(
                        Modifier.weight(1f).height(2.dp).clip(CircleShape)
                            .background(if (i <= controller.index) Color.White else Color.White.copy(alpha = 0.20f))
                    )
                }
            }
            AnimatedContent(
                targetState = controller.index,
                transitionSpec = {
                    (fadeIn() + slideInHorizontally { it / 12 }) togetherWith
                        (fadeOut() + slideOutHorizontally { -it / 16 })
                },
                label = "bl-spotlight-step"
            ) { page ->
                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text(
                        controller.steps[page].title,
                        color = Color.White,
                        fontSize = 16.sp,
                        fontWeight = FontWeight.ExtraBold,
                        letterSpacing = 0.4.sp
                    )
                    Text(
                        controller.steps[page].message,
                        color = Color(0xFFD4D9E1),
                        fontSize = 10.sp,
                        lineHeight = 14.sp,
                        fontWeight = FontWeight.Medium
                    )
                }
            }
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                OutlinedButton(
                    onClick = { controller.skip() },
                    shape = RoundedCornerShape(10.dp),
                    border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.34f)),
                    contentPadding = PaddingValues(horizontal = 10.dp, vertical = 5.dp),
                    colors = ButtonDefaults.outlinedButtonColors(contentColor = Color.White)
                ) {
                    Text("ПРОПУСТИТЬ", fontSize = 8.sp, fontWeight = FontWeight.Bold)
                }
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    if (controller.index > 0) {
                        OutlinedButton(
                            onClick = { controller.back() },
                            shape = RoundedCornerShape(10.dp),
                            border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.34f)),
                            contentPadding = PaddingValues(horizontal = 10.dp, vertical = 5.dp),
                            colors = ButtonDefaults.outlinedButtonColors(contentColor = Color.White)
                        ) {
                            Text("НАЗАД", fontSize = 8.sp, fontWeight = FontWeight.Bold)
                        }
                    }
                    Button(
                        onClick = { controller.next() },
                        shape = RoundedCornerShape(10.dp),
                        contentPadding = PaddingValues(horizontal = 13.dp, vertical = 5.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = Color.White, contentColor = Color(0xFF090B0E))
                    ) {
                        Text(
                            if (controller.index == controller.steps.lastIndex) "ЗАВЕРШИТЬ" else "ДАЛЕЕ",
                            fontSize = 8.sp,
                            fontWeight = FontWeight.Black
                        )
                    }
                }
            }
        }
    }
}
