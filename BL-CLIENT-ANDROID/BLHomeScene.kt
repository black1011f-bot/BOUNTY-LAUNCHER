package com.israadev.nuxlauncher.ui.screens

import androidx.compose.material.icons.outlined.VolumeOff
import androidx.compose.material.icons.outlined.VolumeUp
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import com.israadev.nuxlauncher.ui.components.BLSoundEffects
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.outlined.Extension
import androidx.compose.material.icons.outlined.Person
import androidx.compose.material.icons.outlined.Tune
import androidx.compose.material.icons.outlined.ViewList
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.layout.boundsInRoot
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.core.models.Instance
import com.israadev.nuxlauncher.core.models.UserAccount

private val BLInk = Color(0xFF080A0D)
private val BLSurface = Color(0xFF14181E)
private val BLSurface2 = Color(0xFF20262E)
private val BLLine = Color(0xFF343D47)
private val BLWhite = Color(0xFFF4F6F8)
private val BLMuted = Color(0xFFADB6C1)
private val BLAction = Color(0xFF353D47)

@Composable
fun BLHomeScene(
    instance: Instance?, isReady: Boolean, account: UserAccount?,
    showSkin: Boolean, skinScale: Float, rendererLabel: String,
    onOpenAbout: () -> Unit, onOpenHelp: () -> Unit,
    onPickInstance: () -> Unit, onPlay: () -> Unit,
    onCreateInstance: () -> Unit, onEditInstance: () -> Unit,
    onNavigate: (String) -> Unit, startInset: Dp, endInset: Dp,
    modifier: Modifier = Modifier
) {
    @Suppress("UNUSED_VARIABLE")
    val compatibility = Triple(showSkin, skinScale, startInset + endInset)
    val context = LocalContext.current
    var soundEnabled by remember(context) { mutableStateOf(BLSoundEffects.isEnabled()) }
    val appVersion = remember(context) {
        runCatching { context.packageManager.getPackageInfo(context.packageName, 0).versionName }
            .getOrNull()?.let { "Версия " + it } ?: "BOUNTY CLIENT"
    }
    val guide = LocalBLGuideController.current
    val accountName = account?.username ?: "Гость"
    val accountDescription = when {
        account == null -> "Добавь аккаунт для входа в игру"
        account.isOffline -> "Локальный профиль"
        else -> "Аккаунт Minecraft подключён"
    }
    val loader = instance?.let {
        if (it.loader.contains("rust", true) || it.loader.contains("starling", true) ||
            it.loader.contains("horizon", true)) "Устаревшая сборка" else it.loader.uppercase()
    } ?: "Не выбран"
    val renderer = rendererLabel.takeIf {
        it.isNotBlank() && !it.contains("rust", true) && !it.contains("starling", true)
    } ?: "Автоматически"

    BoxWithConstraints(modifier.fillMaxSize().background(Color.Black)) {
        if (maxWidth >= 620.dp) {
            Row(Modifier.fillMaxSize().padding(20.dp), horizontalArrangement = Arrangement.spacedBy(18.dp)) {
                Column(
                    Modifier.weight(0.9f).fillMaxHeight().clip(RoundedCornerShape(22.dp))
                        .background(Color(0xFF080808)).border(1.dp, Color(0xFF303030), RoundedCornerShape(22.dp))
                        .padding(18.dp),
                    verticalArrangement = Arrangement.spacedBy(16.dp)
                ) {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        Image(painterResource(com.israadev.nuxlauncher.R.drawable.bl_client_icon),
                            "Значок BOUNTY CLIENT", Modifier.size(52.dp), contentScale = ContentScale.Fit)
                        Column(Modifier.weight(1f)) {
                            Text("BOUNTY CLIENT", color = Color.White, fontSize = 18.sp, fontWeight = FontWeight.ExtraBold)
                            Text("КЛИЕНТ MINECRAFT JAVA", color = Color.White, fontSize = 9.sp, fontWeight = FontWeight.Bold)
                        }
                    }
                    Box(Modifier.fillMaxWidth().height(1.dp).background(Color(0xFF303030)))
                    Column(verticalArrangement = Arrangement.spacedBy(3.dp)) {
                        Text("ТВОЯ ИГРА.", color = Color.White, fontSize = 29.sp, fontWeight = FontWeight.ExtraBold)
                        Text("ТВОИ ПРАВИЛА.", color = Color.White, fontSize = 29.sp, fontWeight = FontWeight.ExtraBold)
                        Text("Всё необходимое для Minecraft Java — в одном месте.",
                            color = Color.White, fontSize = 12.sp, lineHeight = 18.sp)
                    }
                    Card(
                        Modifier.fillMaxWidth().onGloballyPositioned { guide?.capture("profile", it.boundsInRoot()) },
                        shape = RoundedCornerShape(16.dp),
                        colors = CardDefaults.cardColors(containerColor = Color.Black),
                        border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFF303030))
                    ) {
                        Row(Modifier.fillMaxWidth().padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                            Surface(Modifier.size(42.dp), shape = CircleShape, color = Color(0xFF111111)) {
                                Box(contentAlignment = Alignment.Center) {
                                    Icon(Icons.Outlined.Person, "Профиль", tint = Color.White)
                                }
                            }
                            Spacer(Modifier.width(10.dp))
                            Column(Modifier.weight(1f)) {
                                Text("ИГРОК", color = Color.White, fontSize = 9.sp, fontWeight = FontWeight.Bold)
                                Text(accountName, color = Color.White, fontSize = 14.sp, fontWeight = FontWeight.Bold,
                                    maxLines = 1, overflow = TextOverflow.Ellipsis)
                                Text(accountDescription, color = Color.White, fontSize = 10.sp, maxLines = 2)
                            }
                            HomeHeaderAction("АККАУНТЫ") { onNavigate("accounts") }
                        }
                    }
                    Spacer(Modifier.weight(1f))
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        HomeSoundAction(soundEnabled) {
                            soundEnabled = !soundEnabled
                            BLSoundEffects.setEnabled(context, soundEnabled)
                        }
                        HomeHeaderAction("СПРАВКА") { if (guide != null) guide.start() else onOpenHelp() }
                        HomeHeaderAction("О КЛИЕНТЕ", onOpenAbout)
                    }
                    Text(appVersion, color = Color.White, fontSize = 10.sp)
                }
                Column(
                    Modifier.weight(1.35f).fillMaxHeight().verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(13.dp)
                ) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f)) {
                            Text("ГЛАВНАЯ", color = Color.White, fontSize = 10.sp, fontWeight = FontWeight.Bold)
                            Text("Подготовься к игре", color = Color.White, fontSize = 23.sp, fontWeight = FontWeight.ExtraBold)
                        }
                        Text("JAVA EDITION", color = Color.White, fontSize = 9.sp, fontWeight = FontWeight.Bold)
                    }
                    Card(
                        Modifier.fillMaxWidth().onGloballyPositioned { guide?.capture("version", it.boundsInRoot()) },
                        shape = RoundedCornerShape(20.dp),
                        colors = CardDefaults.cardColors(containerColor = Color(0xFF080808)),
                        border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFF303030))
                    ) {
                        Column(Modifier.fillMaxWidth().padding(18.dp), verticalArrangement = Arrangement.spacedBy(11.dp)) {
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Icon(Icons.Outlined.ViewList, null, tint = Color.White, modifier = Modifier.size(18.dp))
                                Spacer(Modifier.width(8.dp))
                                Text("ВЫБРАННАЯ СБОРКА", color = Color.White, fontSize = 10.sp, fontWeight = FontWeight.Bold)
                            }
                            Text(instance?.name ?: "Сборка не выбрана", color = Color.White, fontSize = 20.sp,
                                fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                            Text(instance?.let { "Minecraft " + it.mcVersion + " • " + loader }
                                ?: "Выбери готовую сборку или создай новую.",
                                color = Color.White, fontSize = 12.sp)
                            Row(horizontalArrangement = Arrangement.spacedBy(9.dp)) {
                                OutlinedButton(onClick = onPickInstance, Modifier.weight(1f).height(46.dp),
                                    shape = RoundedCornerShape(12.dp),
                                    border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFF303030)),
                                    colors = ButtonDefaults.outlinedButtonColors(contentColor = Color.White)) {
                                    Text("ВЫБРАТЬ СБОРКУ", fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                }
                                if (instance != null) {
                                    OutlinedButton(onClick = onEditInstance, Modifier.weight(1f).height(46.dp),
                                        shape = RoundedCornerShape(12.dp),
                                        border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFF303030)),
                                        colors = ButtonDefaults.outlinedButtonColors(contentColor = Color.White)) {
                                        Text("НАСТРОИТЬ", fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                    }
                                }
                            }
                        }
                    }
                    Button(
                        onClick = onPlay,
                        Modifier.fillMaxWidth().height(62.dp).onGloballyPositioned { guide?.capture("play", it.boundsInRoot()) },
                        shape = RoundedCornerShape(16.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = Color.White, contentColor = Color.Black,
                            disabledContainerColor = Color(0xFF242424), disabledContentColor = Color.White),
                        enabled = instance != null
                    ) {
                        Icon(Icons.Filled.PlayArrow, null, modifier = Modifier.size(25.dp))
                        Spacer(Modifier.width(9.dp))
                        Text(when {
                            instance == null -> "СНАЧАЛА СОЗДАЙ СБОРКУ"
                            isReady -> "ЗАПУСТИТЬ ИГРУ"
                            else -> "СКАЧАТЬ И УСТАНОВИТЬ"
                        }, fontSize = 13.sp, fontWeight = FontWeight.ExtraBold)
                    }
                    OutlinedButton(
                        onClick = onCreateInstance,
                        Modifier.fillMaxWidth().height(50.dp).onGloballyPositioned { guide?.capture("create", it.boundsInRoot()) },
                        shape = RoundedCornerShape(14.dp),
                        border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFF303030)),
                        colors = ButtonDefaults.outlinedButtonColors(contentColor = Color.White)
                    ) {
                        Icon(Icons.Filled.Add, null, modifier = Modifier.size(19.dp))
                        Spacer(Modifier.width(8.dp))
                        Text("СОЗДАТЬ НОВУЮ СБОРКУ", fontSize = 12.sp, fontWeight = FontWeight.Bold)
                    }
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        BLQuickCard(Modifier.weight(1f).onGloballyPositioned { guide?.capture("mods", it.boundsInRoot()) },
                            "МОДЫ И ТЕКСТУРЫ", "Дополнения для игры",
                            { Icon(Icons.Outlined.Extension, null, tint = Color.White, modifier = Modifier.size(21.dp)) }) {
                            onNavigate("mods")
                        }
                        BLQuickCard(Modifier.weight(1f).onGloballyPositioned { guide?.capture("controls", it.boundsInRoot()) },
                            "УПРАВЛЕНИЕ", "Настройка кнопок",
                            { Icon(Icons.Outlined.Tune, null, tint = Color.White, modifier = Modifier.size(21.dp)) }) {
                            onNavigate("gui_editor")
                        }
                    }
                    Card(Modifier.fillMaxWidth(), shape = RoundedCornerShape(16.dp),
                        colors = CardDefaults.cardColors(containerColor = Color(0xFF080808)),
                        border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFF303030))) {
                        Column(Modifier.padding(15.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            Text("СОСТОЯНИЕ ИГРЫ", color = Color.White, fontSize = 10.sp, fontWeight = FontWeight.Bold)
                            HomeInfoRow("Графический движок", renderer)
                            HomeInfoRow("Версия Minecraft", instance?.mcVersion ?: "Не выбрана")
                            HomeInfoRow("Готовность", if (isReady) "Можно запускать" else "Нужна установка")
                        }
                    }
                }
            }
        } else {
            Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(14.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Image(painterResource(com.israadev.nuxlauncher.R.drawable.bl_client_icon),
                        "Значок BOUNTY CLIENT", Modifier.size(44.dp), contentScale = ContentScale.Fit)
                    Spacer(Modifier.width(9.dp))
                    Column(Modifier.weight(1f)) {
                        Text("BOUNTY CLIENT", color = Color.White, fontSize = 17.sp, fontWeight = FontWeight.ExtraBold)
                        Text("КЛИЕНТ MINECRAFT JAVA", color = Color.White, fontSize = 9.sp, fontWeight = FontWeight.Bold)
                    }
                    HomeSoundAction(soundEnabled) {
                        soundEnabled = !soundEnabled
                        BLSoundEffects.setEnabled(context, soundEnabled)
                    }
                }
                Text("ТВОЯ ИГРА. ТВОИ ПРАВИЛА.", color = Color.White, fontSize = 23.sp, fontWeight = FontWeight.ExtraBold)
                Card(Modifier.fillMaxWidth().onGloballyPositioned { guide?.capture("profile", it.boundsInRoot()) },
                    colors = CardDefaults.cardColors(containerColor = Color(0xFF080808)),
                    border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFF303030))) {
                    Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Outlined.Person, "Профиль", tint = Color.White)
                        Spacer(Modifier.width(8.dp))
                        Column(Modifier.weight(1f)) {
                            Text(accountName, color = Color.White, fontWeight = FontWeight.Bold)
                            Text(accountDescription, color = Color.White, fontSize = 10.sp)
                        }
                        HomeHeaderAction("АККАУНТЫ") { onNavigate("accounts") }
                    }
                }
                Text(instance?.name ?: "Сборка не выбрана", color = Color.White, fontSize = 18.sp, fontWeight = FontWeight.Bold)
                Text(instance?.let { "Minecraft " + it.mcVersion + " • " + loader } ?: "Выбери сборку или создай новую.",
                    color = Color.White, fontSize = 11.sp)
                Button(onClick = onPlay, enabled = instance != null, modifier = Modifier.fillMaxWidth().height(54.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = Color.White, contentColor = Color.Black)) {
                    Text(if (isReady) "ЗАПУСТИТЬ ИГРУ" else "СКАЧАТЬ И УСТАНОВИТЬ", fontWeight = FontWeight.Bold)
                }
                OutlinedButton(onClick = onPickInstance, modifier = Modifier.fillMaxWidth(),
                    border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFF303030)),
                    colors = ButtonDefaults.outlinedButtonColors(contentColor = Color.White)) { Text("ВЫБРАТЬ СБОРКУ") }
                OutlinedButton(onClick = onCreateInstance, modifier = Modifier.fillMaxWidth(),
                    border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFF303030)),
                    colors = ButtonDefaults.outlinedButtonColors(contentColor = Color.White)) { Text("СОЗДАТЬ НОВУЮ СБОРКУ") }
                Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                    HomeHeaderAction("СПРАВКА") { if (guide != null) guide.start() else onOpenHelp() }
                    HomeHeaderAction("О КЛИЕНТЕ", onOpenAbout)
                    HomeHeaderAction("МОДЫ") { onNavigate("mods") }
                    HomeHeaderAction("УПРАВЛЕНИЕ") { onNavigate("gui_editor") }
                }
                Text(appVersion, color = Color.White, fontSize = 10.sp)
            }
        }
        guide?.let { BLSpotlightGuideOverlay(it) }
    }
}

@Composable
private fun HomeSoundAction(enabled: Boolean, onClick: () -> Unit) {
    Surface(
        modifier = Modifier.size(39.dp).clickable(onClick = onClick),
        color = BLSurface2,
        shape = RoundedCornerShape(11.dp),
        border = androidx.compose.foundation.BorderStroke(1.dp, BLLine)
    ) {
        Box(contentAlignment = Alignment.Center) {
            Icon(
                imageVector = if (enabled) Icons.Outlined.VolumeUp else Icons.Outlined.VolumeOff,
                contentDescription = if (enabled) "Выключить звуки интерфейса" else "Включить звуки интерфейса",
                tint = if (enabled) BLWhite else BLMuted,
                modifier = Modifier.size(19.dp)
            )
        }
    }
}

@Composable
private fun HomeHeaderAction(label: String, onClick: () -> Unit) {
    Surface(
        modifier = Modifier.height(39.dp).clickable(onClick = onClick),
        color = BLSurface2, shape = RoundedCornerShape(11.dp),
        border = androidx.compose.foundation.BorderStroke(1.dp, BLLine)
    ) {
        Box(Modifier.padding(horizontal = 10.dp), contentAlignment = Alignment.Center) {
            Text(label, color = BLWhite, fontWeight = FontWeight.Bold, fontSize = 10.sp, maxLines = 1)
        }
    }
}

@Composable
private fun HomeInfoRow(label: String, value: String) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text(label, color = BLMuted, fontSize = 12.sp, modifier = Modifier.weight(1f))
        Text(value, color = BLWhite, fontSize = 12.sp, fontWeight = FontWeight.SemiBold,
            maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

@Composable
private fun BLQuickCard(
    modifier: Modifier,
    title: String,
    subtitle: String,
    icon: @Composable () -> Unit,
    onClick: () -> Unit
) {
    Column(
        modifier = modifier.heightIn(min = 112.dp)
            .clip(RoundedCornerShape(16.dp)).background(BLSurface)
            .border(1.dp, BLLine, RoundedCornerShape(16.dp))
            .clickable(onClick = onClick).padding(13.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        icon()
        Text(title, color = BLWhite, fontWeight = FontWeight.Bold, fontSize = 11.sp,
            lineHeight = 14.sp, maxLines = 2, overflow = TextOverflow.Ellipsis)
        Text(subtitle, color = BLMuted, fontSize = 10.sp,
            lineHeight = 14.sp, maxLines = 2, overflow = TextOverflow.Ellipsis)
    }
}
