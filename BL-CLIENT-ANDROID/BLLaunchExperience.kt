package com.israadev.nuxlauncher.ui.screens

import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.animation.togetherWith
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
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathOperation
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.RoundRect
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import com.israadev.nuxlauncher.R
import com.israadev.nuxlauncher.ui.components.BLSoundEffects
import kotlinx.coroutines.delay

private val BLIntroBlack = Color(0xFF07090C)
private val BLIntroPanel = Color(0xFF10141A)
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
            prefs.edit().putBoolean("first_spotlight_guide_059_done", true).apply()
        }
    }
    var splashVisible by rememberSaveable { mutableStateOf(true) }

    LaunchedEffect(Unit) {
        BLSoundEffects.playStartup()
        delay(1550)
        splashVisible = false
        if (!prefs.getBoolean("first_spotlight_guide_059_done", false)) {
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
    LaunchedEffect(Unit) {
        delay(180)
        titleVisible = true
    }

    Box(Modifier.fillMaxSize().background(BLIntroBlack)) {
        Image(
            painter = painterResource(R.drawable.bl_minecraft_world),
            contentDescription = null,
            modifier = Modifier.fillMaxSize().graphicsLayer {
                scaleX = 1.025f
                scaleY = 1.025f
            },
            contentScale = ContentScale.Crop
        )
        Box(
            Modifier.fillMaxSize().background(
                Brush.verticalGradient(
                    listOf(Color(0xB807090C), Color(0x8507090C), Color(0xEF07090C))
                )
            )
        )
        Box(
            Modifier.fillMaxSize().background(
                Brush.horizontalGradient(
                    listOf(Color(0x8A07090C), Color.Transparent, Color(0x9A07090C))
                )
            )
        )
        Column(
            modifier = Modifier.align(Alignment.Center).padding(20.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Surface(
                modifier = Modifier.size(46.dp),
                shape = RoundedCornerShape(13.dp),
                color = Color.White.copy(alpha = 0.96f),
                shadowElevation = 10.dp
            ) {
                Image(
                    painter = painterResource(R.drawable.bl_client_icon),
                    contentDescription = "BL-Client",
                    modifier = Modifier.fillMaxSize().padding(3.dp),
                    contentScale = ContentScale.Fit
                )
            }
            Spacer(Modifier.height(12.dp))
            AnimatedVisibility(
                visible = titleVisible,
                enter = fadeIn(tween(400)) + slideInHorizontally(tween(400)) { it / 10 }
            ) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Text(
                        "BL-CLIENT",
                        color = BLIntroWhite,
                        fontSize = 25.sp,
                        fontWeight = FontWeight.Black,
                        letterSpacing = 2.6.sp
                    )
                    Spacer(Modifier.height(4.dp))
                    Text(
                        "MINECRAFT JAVA EDITION",
                        color = BLIntroMuted,
                        fontSize = 8.sp,
                        fontWeight = FontWeight.Bold,
                        letterSpacing = 1.8.sp
                    )
                }
            }
            Spacer(Modifier.height(18.dp))
            Box(
                Modifier.width(110.dp).height(2.dp).clip(CircleShape)
                    .background(Color.White.copy(alpha = 0.62f))
            )
        }
        Text(
            "BOUNTY GAMING",
            modifier = Modifier.align(Alignment.BottomCenter).padding(bottom = 16.dp),
            color = BLIntroMuted.copy(alpha = 0.78f),
            fontSize = 8.sp,
            fontWeight = FontWeight.Bold,
            letterSpacing = 2.sp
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
                "В настройках подбери память и рендерер. В редакторе управления перемещай кнопки, меняй их размер и назначай клавиши. В игре боковая панель открывается жестом от левого края.", "05 / 05")
        )
    }
    var pageIndex by rememberSaveable { mutableIntStateOf(0) }
    val complete = { onDismiss() }
    BackHandler(enabled = pageIndex > 0) { pageIndex-- }

    Dialog(onDismissRequest = complete, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        Box(Modifier.fillMaxSize().background(BLIntroBlack)) {
            Image(painterResource(R.drawable.bl_minecraft_world), null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
            Box(Modifier.fillMaxSize().background(
                Brush.horizontalGradient(listOf(Color(0xF0080A0D), Color(0xD9080A0D), Color(0xAA080A0D)))
            ))
            Column(Modifier.fillMaxSize().padding(horizontal = 24.dp, vertical = 18.dp)) {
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
                            colors = ButtonDefaults.buttonColors(containerColor = Color.White, contentColor = BLIntroBlack)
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

@Composable
fun BLFirstWorldHintDialog(onDismiss: () -> Unit) {
    Dialog(
        onDismissRequest = onDismiss,
        properties = DialogProperties(usePlatformDefaultWidth = false, decorFitsSystemWindows = false)
    ) {
        BoxWithConstraints(Modifier.fillMaxSize().background(BLIntroBlack)) {
            Image(
                painter = painterResource(R.drawable.bl_minecraft_world),
                contentDescription = null,
                modifier = Modifier.fillMaxSize(),
                contentScale = ContentScale.Crop
            )

            Canvas(Modifier.fillMaxSize()) {
                // Spotlight highlights the real gesture zone: the strip on the left screen edge.
                val edge = 30.dp.toPx()
                val hole = Rect(0f, size.height * 0.12f, edge, size.height * 0.88f)
                val full = Path().apply { addRect(Rect(0f, 0f, size.width, size.height)) }
                val cutout = Path().apply { addRoundRect(RoundRect(hole, CornerRadius(14.dp.toPx()))) }
                drawPath(Path.combine(PathOperation.Difference, full, cutout), Color(0xE807090D))
                drawRoundRect(
                    color = Color.White.copy(alpha = 0.20f),
                    topLeft = androidx.compose.ui.geometry.Offset(hole.left, hole.top),
                    size = androidx.compose.ui.geometry.Size(hole.width, hole.height),
                    cornerRadius = CornerRadius(14.dp.toPx()),
                    style = androidx.compose.ui.graphics.drawscope.Stroke(width = 8.dp.toPx())
                )
                drawRoundRect(
                    color = Color.White,
                    topLeft = androidx.compose.ui.geometry.Offset(hole.left, hole.top),
                    size = androidx.compose.ui.geometry.Size(hole.width, hole.height),
                    cornerRadius = CornerRadius(14.dp.toPx()),
                    style = androidx.compose.ui.graphics.drawscope.Stroke(width = 1.5.dp.toPx())
                )
            }

            Column(
                modifier = Modifier.align(Alignment.Center)
                    .padding(start = 38.dp, end = 20.dp)
                    .fillMaxWidth()
                    .border(1.dp, Color.White.copy(alpha = 0.18f), RoundedCornerShape(22.dp))
                    .clip(RoundedCornerShape(22.dp))
                    .background(BLIntroPanel)
                    .padding(horizontal = 20.dp, vertical = 18.dp),
                verticalArrangement = Arrangement.spacedBy(11.dp)
            ) {
                Text(
                    "ПАНЕЛЬ BL В ИГРЕ",
                    color = BLIntroWhite,
                    fontSize = 21.sp,
                    fontWeight = FontWeight.Black
                )
                Text(
                    "Подсвеченная полоса слева — зона жеста. Проведи от самого края экрана вправо, чтобы открыть игровую панель. Проведи обратно, чтобы закрыть её.",
                    color = BLIntroMuted,
                    fontSize = 12.sp,
                    lineHeight = 17.sp
                )
                Button(
                    onClick = onDismiss,
                    modifier = Modifier.fillMaxWidth().height(42.dp),
                    shape = RoundedCornerShape(12.dp),
                    colors = ButtonDefaults.buttonColors(
                        containerColor = Color.White,
                        contentColor = BLIntroBlack
                    )
                ) {
                    Text("ПОНЯТНО", fontSize = 10.sp, fontWeight = FontWeight.Black)
                }
                OutlinedButton(
                    onClick = onDismiss,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(12.dp),
                    colors = ButtonDefaults.outlinedButtonColors(contentColor = Color.White)
                ) {
                    Text("ПРОПУСТИТЬ", fontSize = 9.sp, fontWeight = FontWeight.Bold)
                }
            }
        }
    }
}
