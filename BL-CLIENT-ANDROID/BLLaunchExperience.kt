package com.israadev.nuxlauncher.ui.screens

import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.animation.togetherWith
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import com.israadev.nuxlauncher.ui.components.BLSoundEffects
import kotlinx.coroutines.delay

private val BLIntroBlack = Color(0xFF07090C)
private val BLIntroWhite = Color(0xFFF4F6F8)
private val BLIntroMuted = Color(0xFFB2B8C2)

@Composable
fun BLLaunchExperience(content: @Composable () -> Unit) {
    val context = LocalContext.current
    val prefs = remember(context) {
        context.getSharedPreferences("bl_client_ui", android.content.Context.MODE_PRIVATE)
    }
    val guideController = remember(prefs) {
        BLGuideController {
            prefs.edit().putBoolean("first_spotlight_guide_091_done", true).apply()
        }
    }
    var splashVisible by rememberSaveable { mutableStateOf(true) }

    LaunchedEffect(Unit) {
        BLSoundEffects.playStartup()
        delay(2480)
        splashVisible = false
        if (!prefs.getBoolean("first_spotlight_guide_091_done", false)) {
            guideController.start()
        }
    }

    Box(Modifier.fillMaxSize()) {
        CompositionLocalProvider(LocalBLGuideController provides guideController) {
            content()
        }
        AnimatedVisibility(
            visible = splashVisible,
            enter = fadeIn(tween(160)),
            exit = fadeOut(tween(420))
        ) {
            BLIntroSplash()
        }
    }
}

@Composable
private fun BLIntroSplash() {
    var titleVisible by remember { mutableStateOf(false) }
    val lineProgress by animateFloatAsState(
        targetValue = if (titleVisible) 1f else 0f,
        animationSpec = tween(2150, delayMillis = 120, easing = FastOutSlowInEasing),
        label = "bl-intro-progress"
    )
    val atmosphere = rememberInfiniteTransition(label = "bl-intro-atmosphere")
    val drift by atmosphere.animateFloat(
        initialValue = 0f,
        targetValue = 1f,
        animationSpec = androidx.compose.animation.core.infiniteRepeatable(
            animation = tween(9000, easing = androidx.compose.animation.core.LinearEasing),
            repeatMode = androidx.compose.animation.core.RepeatMode.Reverse
        ),
        label = "bl-intro-drift"
    )
    LaunchedEffect(Unit) { delay(180); titleVisible = true }

    Box(
        Modifier.fillMaxSize().background(
            Brush.linearGradient(
                listOf(Color(0xFF050609), Color(0xFF111722), Color(0xFF080A0F))
            )
        )
    ) {
        // Procedural background: no drawable, WEBP or painterResource dependency.
        Canvas(Modifier.fillMaxSize()) {
            val w = size.width
            val h = size.height
            val shift = drift * w * 0.12f
            drawRect(
                brush = Brush.linearGradient(
                    colors = listOf(Color(0xFF101A27), Color(0xFF080A0F), Color(0xFF171D28)),
                    start = Offset(0f, 0f),
                    end = Offset(w, h)
                )
            )
            drawCircle(
                brush = Brush.radialGradient(
                    colors = listOf(Color.White.copy(alpha = 0.15f), Color(0xFF8DA5C4).copy(alpha = 0.045f), Color.Transparent),
                    center = Offset(w * 0.78f - shift, h * 0.28f),
                    radius = w * 0.72f
                ),
                radius = w * 0.72f,
                center = Offset(w * 0.78f - shift, h * 0.28f)
            )
            drawCircle(
                brush = Brush.radialGradient(
                    colors = listOf(Color(0xFFB8C7D9).copy(alpha = 0.10f), Color.Transparent),
                    center = Offset(w * 0.12f + shift, h * 0.82f),
                    radius = w * 0.62f
                ),
                radius = w * 0.62f,
                center = Offset(w * 0.12f + shift, h * 0.82f)
            )
            drawCircle(
                color = Color.White.copy(alpha = 0.055f),
                radius = w * 0.34f,
                center = Offset(w * 0.82f - shift * 0.35f, h * 0.28f),
                style = Stroke(width = 1.2.dp.toPx())
            )
            drawCircle(
                color = Color.White.copy(alpha = 0.035f),
                radius = w * 0.43f,
                center = Offset(w * 0.82f - shift * 0.35f, h * 0.28f),
                style = Stroke(width = 1.dp.toPx())
            )
        }

        Column(
            Modifier.align(Alignment.Center)
                .fillMaxWidth(0.84f)
                .widthIn(max = 440.dp)
                .clip(RoundedCornerShape(30.dp))
                .background(Color.White.copy(alpha = 0.055f))
                .padding(horizontal = 24.dp, vertical = 34.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            AnimatedVisibility(
                visible = titleVisible,
                enter = fadeIn(tween(520)) + slideInHorizontally(tween(520)) { it / 14 }
            ) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Text(
                        "BL",
                        color = BLIntroWhite,
                        fontSize = 100.sp,
                        lineHeight = 100.sp,
                        fontWeight = FontWeight.Black,
                        fontStyle = FontStyle.Italic,
                        fontFamily = androidx.compose.ui.text.font.FontFamily.SansSerif,
                        letterSpacing = (-8).sp
                    )
                    Spacer(Modifier.height(3.dp))
                    Box(
                        Modifier.width(124.dp).height(3.dp).clip(CircleShape)
                            .background(Brush.horizontalGradient(listOf(Color.Transparent, Color.White, Color.Transparent)))
                    )
                    Spacer(Modifier.height(14.dp))
                    Text(
                        "BL-CLIENT",
                        color = BLIntroWhite,
                        fontSize = 23.sp,
                        fontWeight = FontWeight.Black,
                        fontStyle = FontStyle.Italic,
                        letterSpacing = 2.0.sp
                    )
                    Spacer(Modifier.height(7.dp))
                    Text(
                        "MINECRAFT JAVA EDITION",
                        color = BLIntroMuted.copy(alpha = 0.85f),
                        fontSize = 9.sp,
                        fontWeight = FontWeight.Bold,
                        letterSpacing = 2.1.sp
                    )
                }
            }
            Spacer(Modifier.height(38.dp))
            Text(
                "ЗАПУСК КЛИЕНТА",
                color = Color.White.copy(alpha = 0.92f),
                fontSize = 10.sp,
                fontWeight = FontWeight.Bold,
                letterSpacing = 2.0.sp
            )
            Spacer(Modifier.height(13.dp))
            Box(
                Modifier.fillMaxWidth().height(5.dp).clip(CircleShape)
                    .background(Color.White.copy(alpha = 0.14f))
            ) {
                Box(
                    Modifier.fillMaxHeight()
                        .fillMaxWidth(lineProgress.coerceIn(0f, 1f))
                        .clip(CircleShape)
                        .background(Brush.horizontalGradient(listOf(Color(0xFFB9C7D8), Color.White)))
                )
            }
            Spacer(Modifier.height(10.dp))
            Text(
                (lineProgress * 100f).toInt().coerceIn(0, 100).toString() + "%",
                color = Color.White.copy(alpha = 0.9f),
                fontSize = 13.sp,
                fontWeight = FontWeight.Bold
            )
        }
        Text(
            "BL-CLIENT  •  ANDROID",
            Modifier.align(Alignment.BottomCenter).padding(bottom = 22.dp),
            color = Color.White.copy(alpha = 0.34f),
            fontSize = 8.sp,
            fontWeight = FontWeight.SemiBold,
            letterSpacing = 1.8.sp
        )
    }
}

private data class GuidePage(val title: String, val body: String, val counter: String)

@Composable
fun BLGuideDialog(onDismiss: () -> Unit) {
    val pages = remember {
        listOf(
            GuidePage("ТВОЙ BL-CLIENT",
                "Это клиент Minecraft Java Edition для Android. На главной странице выбирай сборку, запускай игру и открывай остальные разделы.", "01 / 05"),
            GuidePage("АККАУНТЫ",
                "Добавь Microsoft для официальной авторизации или офлайн-профиль для одиночной игры и серверов, которые разрешают такой вход.", "02 / 05"),
            GuidePage("ВЕРСИИ И УСТАНОВКА",
                "Создай сборку, выбери версию Minecraft и загрузчик. BL-Client сам скачает игровые файлы, библиотеки и нужную Java-среду. После завершения нажми «Играть».", "03 / 05"),
            GuidePage("МОДЫ И СБОРКИ",
                "В разделе «Моды» устанавливай моды, ресурс-паки, шейдеры и сборки. Во вкладке установленных можно проверять содержимое выбранной сборки.", "04 / 05"),
            GuidePage("УПРАВЛЕНИЕ И ГРАФИКА",
                "В настройках подбери объём памяти и графический рендерер. В редакторе управления перемещай кнопки, меняй их размер и назначай клавиши Minecraft.", "05 / 05")
        )
    }
    var pageIndex by rememberSaveable { mutableIntStateOf(0) }
    val complete = { onDismiss() }
    BackHandler(enabled = pageIndex > 0) { pageIndex-- }

    Dialog(onDismissRequest = complete, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        Box(Modifier.fillMaxSize().background(
            Brush.verticalGradient(listOf(Color(0xFF151A20), Color(0xFF090C10), BLIntroBlack))
        )) {
            Column(Modifier.fillMaxSize().padding(horizontal = 20.dp, vertical = 18.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text("ПЕРВОЕ ЗНАКОМСТВО", color = BLIntroMuted, fontSize = 9.sp,
                            fontWeight = FontWeight.Bold, letterSpacing = 1.8.sp)
                        Text("Настрой BL-Client под себя", color = BLIntroWhite,
                            fontSize = 17.sp, fontWeight = FontWeight.Bold)
                    }
                    Text(pages[pageIndex].counter, color = BLIntroMuted, fontSize = 11.sp,
                        fontWeight = FontWeight.SemiBold)
                }
                Spacer(Modifier.height(12.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                    pages.indices.forEach { index ->
                        Box(Modifier.weight(1f).height(3.dp).clip(CircleShape)
                            .background(if (index <= pageIndex) Color.White else Color.White.copy(alpha = 0.20f)))
                    }
                }
                Spacer(Modifier.height(24.dp))
                AnimatedContent(
                    targetState = pageIndex,
                    transitionSpec = {
                        (fadeIn(tween(220)) + slideInHorizontally(tween(280)) { it / 7 }) togetherWith
                            (fadeOut(tween(150)) + slideOutHorizontally(tween(200)) { -it / 9 })
                    },
                    label = "bl-guide-pages"
                ) { index ->
                    val page = pages[index]
                    Column(Modifier.fillMaxWidth(0.88f), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        Text(page.title, color = BLIntroWhite, fontSize = 28.sp, lineHeight = 32.sp,
                            fontWeight = FontWeight.Black, letterSpacing = 0.6.sp)
                        Text(page.body, color = Color(0xFFD4D9E1), fontSize = 15.sp,
                            lineHeight = 22.sp, fontWeight = FontWeight.Medium)
                    }
                }
                Spacer(Modifier.weight(1f))
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically) {
                    OutlinedButton(
                        onClick = complete,
                        shape = RoundedCornerShape(12.dp),
                        border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.42f)),
                        colors = ButtonDefaults.outlinedButtonColors(
                            containerColor = Color(0x5520242A), contentColor = Color.White
                        )
                    ) { Text("ПРОПУСТИТЬ", fontSize = 10.sp, fontWeight = FontWeight.Bold) }
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        if (pageIndex > 0) {
                            OutlinedButton(
                                onClick = { pageIndex-- },
                                shape = RoundedCornerShape(12.dp),
                                border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.42f)),
                                colors = ButtonDefaults.outlinedButtonColors(contentColor = Color.White)
                            ) { Text("НАЗАД", fontSize = 10.sp, fontWeight = FontWeight.Bold) }
                        }
                        Button(
                            onClick = { if (pageIndex < pages.lastIndex) pageIndex++ else complete() },
                            shape = RoundedCornerShape(12.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF353D47), contentColor = Color.White)
                        ) {
                            Text(if (pageIndex == pages.lastIndex) "ЗАВЕРШИТЬ" else "ПРОДОЛЖИТЬ",
                                fontSize = 10.sp, fontWeight = FontWeight.Black, letterSpacing = 0.6.sp)
                        }
                    }
                }
            }
        }
    }
}
