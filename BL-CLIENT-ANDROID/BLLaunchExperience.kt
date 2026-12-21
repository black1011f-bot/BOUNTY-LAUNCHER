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
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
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
    var splashVisible by rememberSaveable { mutableStateOf(true) }
    var firstGuideVisible by rememberSaveable { mutableStateOf(false) }

    LaunchedEffect(Unit) {
        BLSoundEffects.playStartup()
        delay(1850)
        splashVisible = false
        if (!prefs.getBoolean("first_guide_done", false)) firstGuideVisible = true
    }

    Box(Modifier.fillMaxSize()) {
        content()
        AnimatedVisibility(visible = splashVisible, enter = fadeIn(tween(160)), exit = fadeOut(tween(520))) {
            BLIntroSplash()
        }
        if (firstGuideVisible) {
            BLGuideDialog(onDismiss = {
                prefs.edit().putBoolean("first_guide_done", true).apply()
                firstGuideVisible = false
            })
        }
    }
}

@Composable
private fun BLIntroSplash() {
    val motion = rememberInfiniteTransition(label = "bl-splash")
    val zoom by motion.animateFloat(
        1.02f, 1.10f,
        infiniteRepeatable(tween(5600, easing = FastOutSlowInEasing)),
        label = "bl-splash-zoom"
    )
    val glow by motion.animateFloat(
        0.18f, 0.70f,
        infiniteRepeatable(
            tween(1400, easing = FastOutSlowInEasing),
            androidx.compose.animation.core.RepeatMode.Reverse
        ),
        label = "bl-splash-glow"
    )
    var titleVisible by remember { mutableStateOf(false) }
    LaunchedEffect(Unit) { delay(260); titleVisible = true }

    Box(Modifier.fillMaxSize().background(BLIntroBlack)) {
        Image(
            painterResource(R.drawable.bl_minecraft_world),
            contentDescription = null,
            modifier = Modifier.fillMaxSize().graphicsLayer { scaleX = zoom; scaleY = zoom },
            contentScale = ContentScale.Crop
        )
        Box(Modifier.fillMaxSize().background(
            Brush.verticalGradient(listOf(Color(0xA807090C), Color(0x7807090C), Color(0xE807090C)))
        ))
        Box(Modifier.fillMaxSize().background(
            Brush.horizontalGradient(listOf(Color(0x9007090C), Color.Transparent, Color(0xAA07090C)))
        ))
        Column(Modifier.align(Alignment.Center).padding(24.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Surface(Modifier.size(82.dp), shape = RoundedCornerShape(23.dp),
                color = Color.White.copy(alpha = 0.96f), shadowElevation = 24.dp) {
                Image(
                    painterResource(R.drawable.bl_client_icon),
                    contentDescription = "BL-Client",
                    modifier = Modifier.fillMaxSize().padding(5.dp),
                    contentScale = ContentScale.Fit
                )
            }
            Spacer(Modifier.height(18.dp))
            AnimatedVisibility(visible = titleVisible, enter = fadeIn(tween(520)) + slideInHorizontally(tween(520)) { it / 6 }) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Text("BL-CLIENT", color = BLIntroWhite, fontSize = 31.sp,
                        fontWeight = FontWeight.Black, letterSpacing = 3.2.sp)
                    Spacer(Modifier.height(5.dp))
                    Text("MINECRAFT JAVA EDITION", color = BLIntroMuted, fontSize = 10.sp,
                        fontWeight = FontWeight.Bold, letterSpacing = 2.2.sp)
                }
            }
            Spacer(Modifier.height(27.dp))
            Box(Modifier.width(150.dp).height(3.dp).clip(CircleShape).background(Color.White.copy(alpha = 0.17f))) {
                Box(Modifier.fillMaxWidth(0.58f).fillMaxHeight().clip(CircleShape)
                    .background(Color.White.copy(alpha = glow)))
            }
        }
        Text("BOUNTY GAMING", modifier = Modifier.align(Alignment.BottomCenter).padding(bottom = 22.dp),
            color = BLIntroMuted.copy(alpha = 0.78f), fontSize = 9.sp,
            fontWeight = FontWeight.Bold, letterSpacing = 2.4.sp)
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
    Dialog(onDismissRequest = onDismiss, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        Box(Modifier.fillMaxSize().background(BLIntroBlack)) {
            Image(painterResource(R.drawable.bl_minecraft_world), null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
            Box(Modifier.fillMaxSize().background(Color(0xD9080A0D)))
            Column(
                Modifier.align(Alignment.Center).fillMaxWidth(0.82f)
                    .border(1.dp, Color.White.copy(alpha = 0.18f), RoundedCornerShape(24.dp))
                    .clip(RoundedCornerShape(24.dp)).background(BLIntroPanel).padding(24.dp),
                verticalArrangement = Arrangement.spacedBy(13.dp)
            ) {
                Text("ПАНЕЛЬ BL В ИГРЕ", color = BLIntroWhite, fontSize = 23.sp, fontWeight = FontWeight.Black)
                Text(
                    "Проведи пальцем от самого левого края экрана вправо, чтобы открыть игровую панель. Проведи обратно, чтобы закрыть её. Жест не должен мешать обычному управлению.",
                    color = BLIntroMuted, fontSize = 14.sp, lineHeight = 21.sp
                )
                Button(
                    onClick = onDismiss, modifier = Modifier.fillMaxWidth().height(46.dp),
                    shape = RoundedCornerShape(13.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = Color.White, contentColor = BLIntroBlack)
                ) { Text("ПОНЯТНО", fontSize = 11.sp, fontWeight = FontWeight.Black) }
                OutlinedButton(
                    onClick = onDismiss, modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(12.dp),
                    colors = ButtonDefaults.outlinedButtonColors(contentColor = Color.White)
                ) { Text("ПРОПУСТИТЬ", fontSize = 10.sp, fontWeight = FontWeight.Bold) }
            }
        }
    }
}
