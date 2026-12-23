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
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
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
        BLGuideStep(
            "profile",
            "ПРОФИЛЬ ИГРОКА",
            "Здесь отображается активный профиль. Через кнопку «Аккаунты» можно добавить или выбрать игровой аккаунт."
        ),
        BLGuideStep(
            "version",
            "ВЫБРАННАЯ СБОРКА",
            "В этой карточке показана текущая сборка и версия Minecraft. Нажми «Выбрать сборку», чтобы переключиться, или «Настроить», чтобы изменить её параметры."
        ),
        BLGuideStep(
            "play",
            "ЗАПУСК И УСТАНОВКА",
            "Когда сборка готова, эта кнопка запускает Minecraft. При первой установке или отсутствии файлов она начинает загрузку и установку."
        ),
        BLGuideStep(
            "create",
            "СОЗДАНИЕ СБОРКИ",
            "Создай отдельную сборку Minecraft. В следующем окне выберешь версию игры и доступный загрузчик модификаций."
        ),
        BLGuideStep(
            "mods",
            "МОДЫ И ТЕКСТУРЫ",
            "Здесь открывается раздел дополнений: моды, ресурс-паки, шейдеры и другой контент для игры."
        ),
        BLGuideStep(
            "controls",
            "УПРАВЛЕНИЕ",
            "Открой редактор сенсорных кнопок. В нём можно перемещать элементы, менять их размер и подстраивать раскладку под себя."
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
        var hole: Rect? by remember(controller.index, target) { mutableStateOf(null) }
        val targetCenterY = target?.center?.y
        val targetIsLow = targetCenterY?.let { it > with(density) { maxHeight.toPx() * 0.52f } }
        val panelAlignment = when {
            target == null -> Alignment.Center
            targetIsLow == true -> Alignment.TopCenter
            else -> Alignment.BottomCenter
        }

        Canvas(
            modifier = Modifier.fillMaxSize().pointerInput(controller.index) {
                // Пока идёт обучение, случайные касания не активируют элементы под затемнением.
                androidx.compose.foundation.gestures.detectTapGestures(onTap = { })
            }
        ) {
            val padding = 9.dp.toPx()
            val raw = target?.let {
                Rect(
                    left = (it.left - padding).coerceAtLeast(5.dp.toPx()),
                    top = (it.top - padding).coerceAtLeast(5.dp.toPx()),
                    right = (it.right + padding).coerceAtMost(size.width - 5.dp.toPx()),
                    bottom = (it.bottom + padding).coerceAtMost(size.height - 5.dp.toPx())
                )
            }
            val visibleHole = raw?.takeIf {
                it.width > 8.dp.toPx() && it.height > 8.dp.toPx() &&
                    target?.right!! > 0f && target.left < size.width &&
                    target.bottom > 0f && target.top < size.height
            }
            hole = visibleHole

            val full = Path().apply { addRect(Rect(0f, 0f, size.width, size.height)) }
            val cutout = Path().apply {
                visibleHole?.let { addRoundRect(RoundRect(it, CornerRadius(20.dp.toPx()))) }
            }
            val scrim = if (visibleHole != null) {
                Path.combine(PathOperation.Difference, full, cutout)
            } else full
            drawPath(scrim, Color.Black.copy(alpha = 0.94f))

            visibleHole?.let { focus ->
                drawRoundRect(
                    color = Color.White.copy(alpha = 0.10f),
                    topLeft = androidx.compose.ui.geometry.Offset(focus.left, focus.top),
                    size = androidx.compose.ui.geometry.Size(focus.width, focus.height),
                    cornerRadius = CornerRadius(20.dp.toPx())
                )
                drawRoundRect(
                    color = Color.White.copy(alpha = 0.19f),
                    topLeft = androidx.compose.ui.geometry.Offset(focus.left, focus.top),
                    size = androidx.compose.ui.geometry.Size(focus.width, focus.height),
                    cornerRadius = CornerRadius(22.dp.toPx()),
                    style = Stroke(width = 11.dp.toPx())
                )
                drawRoundRect(
                    color = Color.White,
                    topLeft = androidx.compose.ui.geometry.Offset(focus.left, focus.top),
                    size = androidx.compose.ui.geometry.Size(focus.width, focus.height),
                    cornerRadius = CornerRadius(20.dp.toPx()),
                    style = Stroke(width = 1.8.dp.toPx())
                )
            }
        }

        Column(
            modifier = Modifier
                .align(panelAlignment)
                .padding(horizontal = 16.dp, vertical = 14.dp)
                .fillMaxWidth(0.92f)
                .clip(RoundedCornerShape(22.dp))
                .background(
                    Brush.linearGradient(
                        listOf(
                            Color.White.copy(alpha = 0.17f),
                            Color(0xFF171717).copy(alpha = 0.97f),
                            Color(0xFF090909).copy(alpha = 0.99f)
                        )
                    )
                )
                .border(
                    1.dp,
                    Brush.linearGradient(
                        listOf(Color.White.copy(alpha = 0.55f), Color.White.copy(alpha = 0.12f))
                    ),
                    RoundedCornerShape(22.dp)
                )
                .padding(horizontal = 17.dp, vertical = 14.dp),
            verticalArrangement = Arrangement.spacedBy(9.dp)
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    "ИНТЕРАКТИВНОЕ ОБУЧЕНИЕ",
                    modifier = Modifier.weight(1f),
                    color = Color.White.copy(alpha = 0.72f),
                    fontSize = 9.sp,
                    fontWeight = FontWeight.Bold,
                    letterSpacing = 1.2.sp
                )
                Text(
                    (controller.index + 1).toString() + " / " + controller.steps.size,
                    color = Color.White,
                    fontSize = 10.sp,
                    fontWeight = FontWeight.Bold
                )
            }
            Row(horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                controller.steps.indices.forEach { i ->
                    Box(
                        Modifier.weight(1f).height(3.dp).clip(CircleShape)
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
                label = "bl-glass-guide-step"
            ) { page ->
                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text(controller.steps[page].title, color = Color.White,
                        fontSize = 16.sp, fontWeight = FontWeight.ExtraBold, letterSpacing = 0.35.sp)
                    Text(controller.steps[page].message, color = Color.White.copy(alpha = 0.86f),
                        fontSize = 11.sp, lineHeight = 16.sp, fontWeight = FontWeight.Medium)
                    Text("Текущий элемент выделен. Остальная часть экрана затемнена.",
                        color = Color.White.copy(alpha = 0.58f), fontSize = 9.sp, lineHeight = 13.sp)
                }
            }
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                OutlinedButton(
                    onClick = { controller.skip() },
                    shape = RoundedCornerShape(13.dp),
                    border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.38f)),
                    contentPadding = PaddingValues(horizontal = 12.dp, vertical = 7.dp),
                    colors = ButtonDefaults.outlinedButtonColors(contentColor = Color.White)
                ) {
                    Text("ПРОПУСТИТЬ", fontSize = 9.sp, fontWeight = FontWeight.Bold)
                }
                Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                    if (controller.index > 0) {
                        OutlinedButton(
                            onClick = { controller.back() },
                            shape = RoundedCornerShape(13.dp),
                            border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.38f)),
                            contentPadding = PaddingValues(horizontal = 12.dp, vertical = 7.dp),
                            colors = ButtonDefaults.outlinedButtonColors(contentColor = Color.White)
                        ) {
                            Text("НАЗАД", fontSize = 9.sp, fontWeight = FontWeight.Bold)
                        }
                    }
                    Button(
                        onClick = { controller.next() },
                        shape = RoundedCornerShape(13.dp),
                        contentPadding = PaddingValues(horizontal = 16.dp, vertical = 7.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = Color.White, contentColor = Color.Black)
                    ) {
                        Text(
                            if (controller.index == controller.steps.lastIndex) "ЗАВЕРШИТЬ" else "ДАЛЕЕ",
                            fontSize = 9.sp,
                            fontWeight = FontWeight.Black
                        )
                    }
                }
            }
        }
    }
}
