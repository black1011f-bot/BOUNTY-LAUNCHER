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
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.RoundRect
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathOperation
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.unit.dp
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
        BLGuideStep(
            "menu",
            "МЕНЮ РАЗДЕЛОВ",
            "Одна кнопка с тремя полосками открывает все разделы клиента. На главной нет пункта «Главная», а внутри разделов он появляется для быстрого возврата."
        ),
        BLGuideStep(
            "profile",
            "ПРОФИЛЬ ИГРОКА",
            "Здесь указан твой игровой профиль. Нажми «АККАУНТЫ», чтобы добавить новый профиль или сменить текущий."
        ),
        BLGuideStep(
            "version",
            "ВЕРСИЯ MINECRAFT",
            "В этой карточке показана выбранная сборка и версия игры. Нажми «ВЫБРАТЬ СБОРКУ», чтобы выбрать другую."
        ),
        BLGuideStep(
            "play",
            "СКАЧАТЬ ИЛИ ЗАПУСТИТЬ",
            "При первой установке кнопка скачает нужные файлы. Когда игра готова, эта же кнопка запускает Minecraft."
        ),
        BLGuideStep(
            "create",
            "СОЗДАТЬ СБОРКУ",
            "Здесь создаётся отдельная сборка Minecraft. После создания выбери версию игры и нужные параметры."
        ),
        BLGuideStep(
            "mods",
            "МОДЫ И ТЕКСТУРЫ",
            "В этом разделе находятся дополнения для игры: моды, карты, текстуры и другие материалы."
        ),
        BLGuideStep(
            "controls",
            "УПРАВЛЕНИЕ",
            "Выбери раскладку на 2, 3 или 4 пальца, затем передвигай любые кнопки. Кнопку игрового меню тоже можно перетащить в нужное место."
        )
    )

    fun start() {
        index = 0
        visible = true
    }

    fun capture(id: String, rect: Rect) {
        if (rect.width > 0f && rect.height > 0f && targets[id] != rect) {
            targets[id] = rect
        }
    }

    fun next() {
        if (index >= steps.lastIndex) finish() else index++
    }

    fun back() {
        if (index > 0) index-- else finish()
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
        val density = LocalDensity.current
        val targetIsLow = target?.let { it.center.y > with(density) { maxHeight.toPx() * 0.52f } }
        val panelAlignment = when {
            target == null -> Alignment.Center
            targetIsLow == true -> Alignment.TopCenter
            else -> Alignment.BottomCenter
        }

        Canvas(
            modifier = Modifier.fillMaxSize().pointerInput(controller.index) {
                detectTapGestures(onTap = { })
            }
        ) {
            val paddingPx = 10.dp.toPx()
            val raw = target?.let {
                Rect(
                    left = (it.left - paddingPx).coerceAtLeast(5.dp.toPx()),
                    top = (it.top - paddingPx).coerceAtLeast(5.dp.toPx()),
                    right = (it.right + paddingPx).coerceAtMost(size.width - 5.dp.toPx()),
                    bottom = (it.bottom + paddingPx).coerceAtMost(size.height - 5.dp.toPx())
                )
            }
            val onScreen = target != null &&
                target.right > 0f && target.left < size.width &&
                target.bottom > 0f && target.top < size.height
            val focus = raw?.takeIf { onScreen && it.width > 8.dp.toPx() && it.height > 8.dp.toPx() }

            val full = Path().apply { addRect(Rect(0f, 0f, size.width, size.height)) }
            val hole = Path().apply {
                focus?.let { addRoundRect(RoundRect(it, CornerRadius(19.dp.toPx()))) }
            }
            val dimmed = if (focus != null) {
                Path.combine(PathOperation.Difference, full, hole)
            } else full

            drawPath(dimmed, Color.Black.copy(alpha = 0.93f))
            focus?.let {
                drawRoundRect(
                    color = Color.White.copy(alpha = 0.12f),
                    topLeft = androidx.compose.ui.geometry.Offset(it.left, it.top),
                    size = androidx.compose.ui.geometry.Size(it.width, it.height),
                    cornerRadius = CornerRadius(19.dp.toPx())
                )
                drawRoundRect(
                    color = Color.White.copy(alpha = 0.20f),
                    topLeft = androidx.compose.ui.geometry.Offset(it.left, it.top),
                    size = androidx.compose.ui.geometry.Size(it.width, it.height),
                    cornerRadius = CornerRadius(21.dp.toPx()),
                    style = Stroke(width = 10.dp.toPx())
                )
                drawRoundRect(
                    color = Color.White,
                    topLeft = androidx.compose.ui.geometry.Offset(it.left, it.top),
                    size = androidx.compose.ui.geometry.Size(it.width, it.height),
                    cornerRadius = CornerRadius(19.dp.toPx()),
                    style = Stroke(width = 1.8.dp.toPx())
                )
            }
        }

        Column(
            modifier = Modifier
                .align(panelAlignment)
                .padding(horizontal = 12.dp, vertical = 10.dp)
                .fillMaxWidth(0.95f)
                .clip(RoundedCornerShape(20.dp))
                .background(
                    Brush.verticalGradient(
                        listOf(
                            Color.White.copy(alpha = 0.15f),
                            Color(0xF00B0B0B),
                            Color(0xF5090909)
                        )
                    )
                )
                .border(
                    1.dp,
                    Brush.linearGradient(
                        listOf(Color.White.copy(alpha = 0.52f), Color.White.copy(alpha = 0.14f))
                    ),
                    RoundedCornerShape(20.dp)
                )
                .padding(horizontal = 16.dp, vertical = 13.dp),
            verticalArrangement = Arrangement.spacedBy(9.dp)
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    "КАК ПОЛЬЗОВАТЬСЯ КЛИЕНТОМ",
                    modifier = Modifier.weight(1f),
                    color = Color.White.copy(alpha = 0.74f),
                    fontSize = 10.sp,
                    fontWeight = FontWeight.Bold,
                    letterSpacing = 0.8.sp
                )
                Text(
                    (controller.index + 1).toString() + " / " + controller.steps.size,
                    color = Color.White,
                    fontSize = 11.sp,
                    fontWeight = FontWeight.Bold
                )
            }

            Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                controller.steps.indices.forEach { step ->
                    Box(
                        Modifier.weight(1f).height(4.dp).clip(CircleShape)
                            .background(
                                if (step <= controller.index) Color.White
                                else Color.White.copy(alpha = 0.20f)
                            )
                    )
                }
            }

            AnimatedContent(
                targetState = controller.index,
                transitionSpec = {
                    (fadeIn() + slideInHorizontally { it / 14 }) togetherWith
                        (fadeOut() + slideOutHorizontally { -it / 16 })
                },
                label = "bounty-client-guide-step"
            ) { page ->
                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text(
                        controller.steps[page].title,
                        color = Color.White,
                        fontSize = 16.sp,
                        fontWeight = FontWeight.ExtraBold
                    )
                    Text(
                        controller.steps[page].message,
                        color = Color.White.copy(alpha = 0.90f),
                        fontSize = 12.sp,
                        lineHeight = 17.sp,
                        fontWeight = FontWeight.Medium
                    )
                    if (target == null) {
                        Text(
                            "Этот элемент пока не найден на экране. Перейди дальше или вернись к шагу позже.",
                            color = Color.White.copy(alpha = 0.68f),
                            fontSize = 10.sp,
                            lineHeight = 14.sp
                        )
                    } else {
                        Text(
                            "Смотри на элемент с белой рамкой. Остальная часть экрана затемнена.",
                            color = Color.White.copy(alpha = 0.64f),
                            fontSize = 10.sp,
                            lineHeight = 14.sp
                        )
                    }
                }
            }

            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                OutlinedButton(
                    onClick = { controller.skip() },
                    shape = RoundedCornerShape(12.dp),
                    border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.36f)),
                    contentPadding = PaddingValues(horizontal = 12.dp, vertical = 7.dp),
                    colors = ButtonDefaults.outlinedButtonColors(contentColor = Color.White)
                ) {
                    Text("ПРОПУСТИТЬ", fontSize = 9.sp, fontWeight = FontWeight.Bold)
                }

                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    if (controller.index > 0) {
                        OutlinedButton(
                            onClick = { controller.back() },
                            shape = RoundedCornerShape(12.dp),
                            border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.36f)),
                            contentPadding = PaddingValues(horizontal = 12.dp, vertical = 7.dp),
                            colors = ButtonDefaults.outlinedButtonColors(contentColor = Color.White)
                        ) {
                            Text("НАЗАД", fontSize = 9.sp, fontWeight = FontWeight.Bold)
                        }
                    }
                    Button(
                        onClick = { controller.next() },
                        shape = RoundedCornerShape(12.dp),
                        contentPadding = PaddingValues(horizontal = 14.dp, vertical = 7.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = Color.White, contentColor = Color.Black)
                    ) {
                        Text(
                            if (controller.index == controller.steps.lastIndex) "ЗАВЕРШИТЬ"
                            else "ДАЛЕЕ",
                            fontSize = 9.sp,
                            fontWeight = FontWeight.ExtraBold
                        )
                    }
                }
            }
        }
    }
}
