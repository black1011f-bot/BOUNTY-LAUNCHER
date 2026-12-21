package com.israadev.nuxlauncher.ui.screens

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import androidx.compose.ui.platform.LocalContext
import kotlinx.coroutines.delay
import com.israadev.nuxlauncher.R

private val BLIntroBlack = Color(0xFF070809)
private val BLIntroPanel = Color(0xFF13161A)
private val BLIntroWhite = Color(0xFFF3F4F6)
private val BLIntroMuted = Color(0xFFA0A5AE)

@Composable
fun BLLaunchExperience(content: @Composable () -> Unit) {
    val context = LocalContext.current
    val prefs = remember(context) { context.getSharedPreferences("bl_client_ui", android.content.Context.MODE_PRIVATE) }
    var splashVisible by rememberSaveable { mutableStateOf(true) }
    var firstGuideVisible by rememberSaveable { mutableStateOf(false) }

    LaunchedEffect(Unit) {
        delay(1850)
        splashVisible = false
        if (!prefs.getBoolean("first_guide_done", false)) firstGuideVisible = true
    }

    Box(Modifier.fillMaxSize()) {
        content()
        AnimatedVisibility(
            visible = splashVisible,
            enter = fadeIn(tween(160)),
            exit = fadeOut(tween(420))
        ) {
            BLIntroSplash()
        }
        if (firstGuideVisible) {
            BLGuideDialog(
                onDismiss = {
                    prefs.edit().putBoolean("first_guide_done", true).apply()
                    firstGuideVisible = false
                }
            )
        }
    }
}

@Composable
private fun BLIntroSplash() {
    val motion = rememberInfiniteTransition(label = "bl-intro")
    val rotation by motion.animateFloat(
        initialValue = 0f, targetValue = 360f,
        animationSpec = infiniteRepeatable(tween(6800, easing = FastOutSlowInEasing)),
        label = "bl-intro-rotation"
    )
    val glow by motion.animateFloat(
        initialValue = 0.18f, targetValue = 0.58f,
        animationSpec = infiniteRepeatable(tween(1150, easing = FastOutSlowInEasing), androidx.compose.animation.core.RepeatMode.Reverse),
        label = "bl-intro-glow"
    )
    Box(
        Modifier.fillMaxSize().background(
            Brush.linearGradient(listOf(Color(0xFF050607), Color(0xFF111419), Color(0xFF060708)))
        ),
        contentAlignment = Alignment.Center
    ) {
        Canvas(Modifier.fillMaxSize()) {
            val center = androidx.compose.ui.geometry.Offset(size.width / 2f, size.height / 2f)
            val radius = size.minDimension * 0.29f
            drawCircle(Color.White.copy(alpha = 0.045f), radius, center, style = Stroke(width = 1.2.dp.toPx()))
            drawCircle(Color.White.copy(alpha = glow * 0.20f), radius * 0.72f, center, style = Stroke(width = 2.dp.toPx()))
            drawArc(
                color = Color.White.copy(alpha = 0.70f),
                startAngle = rotation,
                sweepAngle = 78f,
                useCenter = false,
                topLeft = androidx.compose.ui.geometry.Offset(center.x - radius, center.y - radius),
                size = androidx.compose.ui.geometry.Size(radius * 2f, radius * 2f),
                style = Stroke(width = 2.4.dp.toPx(), cap = androidx.compose.ui.graphics.StrokeCap.Round)
            )
        }
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            Surface(
                modifier = Modifier.size(82.dp),
                shape = RoundedCornerShape(24.dp),
                color = BLIntroWhite
            ) {
                Box(contentAlignment = Alignment.Center) {
                    Image(
                        painter = painterResource(R.drawable.bl_client_icon),
                        contentDescription = "BL-Client",
                        contentScale = ContentScale.Fit,
                        modifier = Modifier.fillMaxSize().padding(5.dp)
                    )
                }
            }
            Spacer(Modifier.height(20.dp))
            Text("BL-CLIENT", color = BLIntroWhite, fontSize = 28.sp, fontWeight = FontWeight.Black, letterSpacing = 3.sp)
            Spacer(Modifier.height(7.dp))
            Text("MINECRAFT JAVA EDITION", color = BLIntroMuted, fontSize = 10.sp, fontWeight = FontWeight.Bold, letterSpacing = 2.4.sp)
            Spacer(Modifier.height(28.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                repeat(3) { i ->
                    val alpha = (glow + i * 0.12f).coerceIn(0.18f, 0.85f)
                    Box(Modifier.size(5.dp).clip(CircleShape).background(Color.White.copy(alpha = alpha)))
                }
            }
        }
        Text(
            "B O U N T Y   G A M I N G",
            modifier = Modifier.align(Alignment.BottomCenter).padding(bottom = 26.dp),
            color = BLIntroMuted.copy(alpha = 0.62f),
            fontSize = 9.sp,
            fontWeight = FontWeight.Bold,
            letterSpacing = 2.sp
        )
    }
}

@Composable
fun BLGuideDialog(onDismiss: () -> Unit) {
    val pages = remember {
        listOf(
            GuidePage(
                "ТВОЙ BL-CLIENT",
                "Это отдельный клиент для Minecraft Java Edition на Android. Здесь выбираются версии игры, создаются сборки, подключаются аккаунты и настраивается управление."
            ),
            GuidePage(
                "АККАУНТ",
                "Открой вкладку «Аккаунты». Для официальной игры и серверов используй вход Microsoft. Офлайн-профиль предназначен для одиночной игры и серверов, которые разрешают такой вход."
            ),
            GuidePage(
                "ВЕРСИИ И МОДЫ",
                "Нажми «Новая сборка», выбери версию Minecraft и загрузчик. Доступны Vanilla, Fabric, Forge и NeoForge. После создания клиент загрузит необходимые файлы; прогресс установки можно отменить."
            ),
            GuidePage(
                "ПРОИЗВОДИТЕЛЬНОСТЬ И УПРАВЛЕНИЕ",
                "В настройках подбери память, рендерер и разрешение под свой телефон. В редакторе управления можно настроить расположение сенсорных кнопок. Во время игры открой боковую панель BL для быстрых параметров."
            )
        )
    }
    var pageIndex by rememberSaveable { mutableIntStateOf(0) }
    val page = pages[pageIndex]

    Dialog(
        onDismissRequest = onDismiss,
        properties = DialogProperties(usePlatformDefaultWidth = false)
    ) {
        Surface(
            modifier = Modifier.fillMaxWidth(0.82f).widthIn(max = 680.dp),
            shape = RoundedCornerShape(25.dp),
            color = BLIntroPanel,
            border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFF3A3E45)),
            shadowElevation = 22.dp
        ) {
            Column(
                modifier = Modifier.padding(horizontal = 24.dp, vertical = 22.dp),
                verticalArrangement = Arrangement.spacedBy(14.dp)
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("BL-CLIENT / ПЕРВЫЙ ЗАПУСК", color = BLIntroMuted, fontSize = 9.sp,
                        fontWeight = FontWeight.Bold, letterSpacing = 1.4.sp, modifier = Modifier.weight(1f))
                    Text("${pageIndex + 1} / ${pages.size}", color = BLIntroMuted, fontSize = 11.sp)
                }
                Row(horizontalArrangement = Arrangement.spacedBy(5.dp), modifier = Modifier.fillMaxWidth()) {
                    pages.indices.forEach { index ->
                        Box(
                            Modifier.weight(1f).height(3.dp).clip(CircleShape)
                                .background(if (index <= pageIndex) BLIntroWhite else Color(0xFF343840))
                        )
                    }
                }
                Text(page.title, color = BLIntroWhite, fontWeight = FontWeight.Black, fontSize = 24.sp,
                    letterSpacing = 0.7.sp)
                Text(page.body, color = BLIntroMuted, fontSize = 14.sp, lineHeight = 21.sp)
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    OutlinedButton(
                        onClick = onDismiss,
                        shape = RoundedCornerShape(12.dp),
                        colors = ButtonDefaults.outlinedButtonColors(contentColor = BLIntroWhite),
                        border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFF3A3E45))
                    ) {
                        Text("ПРОПУСТИТЬ", fontSize = 10.sp, fontWeight = FontWeight.Bold)
                    }
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        if (pageIndex > 0) {
                            OutlinedButton(
                                onClick = { pageIndex-- },
                                shape = RoundedCornerShape(12.dp),
                                colors = ButtonDefaults.outlinedButtonColors(contentColor = BLIntroWhite),
                                border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFF3A3E45))
                            ) { Text("НАЗАД", fontSize = 10.sp, fontWeight = FontWeight.Bold) }
                        }
                        Button(
                            onClick = { if (pageIndex < pages.lastIndex) pageIndex++ else onDismiss() },
                            shape = RoundedCornerShape(12.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = BLIntroWhite, contentColor = BLIntroBlack)
                        ) {
                            Text(if (pageIndex == pages.lastIndex) "НАЧАТЬ" else "ДАЛЕЕ",
                                fontSize = 10.sp, fontWeight = FontWeight.Black, letterSpacing = 0.8.sp)
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun BLFirstWorldHintDialog(onDismiss: () -> Unit) {
    Dialog(onDismissRequest = onDismiss) {
        Surface(
            modifier = Modifier.fillMaxWidth(0.82f).widthIn(max = 560.dp),
            shape = RoundedCornerShape(22.dp),
            color = BLIntroPanel,
            border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFF3A3E45)),
            shadowElevation = 18.dp
        ) {
            Column(
                modifier = Modifier.padding(22.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                Text("ПАНЕЛЬ BL В ИГРЕ", color = BLIntroWhite, fontSize = 21.sp,
                    fontWeight = FontWeight.Black, letterSpacing = 0.6.sp)
                Text(
                    "Проведи пальцем от самого левого края экрана вправо — откроется игровая панель BL. Проведи в обратную сторону, чтобы закрыть её. Жест срабатывает только у края и не мешает обычному управлению.",
                    color = BLIntroMuted, fontSize = 13.sp, lineHeight = 19.sp
                )
                Text(
                    "Расположение и размер сенсорных кнопок можно изменить в главном меню: «Управление».",
                    color = BLIntroMuted, fontSize = 12.sp, lineHeight = 18.sp
                )
                Button(
                    onClick = onDismiss,
                    modifier = Modifier.fillMaxWidth().height(44.dp),
                    shape = RoundedCornerShape(12.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = BLIntroWhite, contentColor = BLIntroBlack)
                ) {
                    Text("ПОНЯТНО", fontSize = 11.sp, fontWeight = FontWeight.Black, letterSpacing = 1.sp)
                }
            }
        }
    }
}

private data class GuidePage(val title: String, val body: String)
