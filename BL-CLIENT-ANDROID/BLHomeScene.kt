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
    instance: Instance?,
    isReady: Boolean,
    account: UserAccount?,
    showSkin: Boolean,
    skinScale: Float,
    rendererLabel: String,
    onOpenAbout: () -> Unit,
    onOpenHelp: () -> Unit,
    onPickInstance: () -> Unit,
    onPlay: () -> Unit,
    onCreateInstance: () -> Unit,
    onEditInstance: () -> Unit,
    onNavigate: (String) -> Unit,
    startInset: Dp,
    endInset: Dp,
    modifier: Modifier = Modifier
) {
    @Suppress("UNUSED_VARIABLE")
    val compatibility = Triple(showSkin, skinScale, startInset + endInset)
    val context = LocalContext.current
    var soundEnabled by remember(context) { mutableStateOf(BLSoundEffects.isEnabled()) }
    val appVersion = remember(context) {
        runCatching { context.packageManager.getPackageInfo(context.packageName, 0).versionName }
            .getOrNull()?.let { "v$it" } ?: "BL-CLIENT"
    }
    val guideController = LocalBLGuideController.current
    val accountName = account?.username ?: "Гость"
    val accountDescription = when {
        account == null -> "Добавь аккаунт для входа в игру"
        account.isOffline -> "Локальный профиль"
        else -> "Аккаунт Minecraft подключён"
    }
    val loaderLabel = instance?.let {
        if (it.loader.contains("rust", true) || it.loader.contains("starling", true) ||
            it.loader.contains("horizon", true)) "Устаревшая сборка"
        else it.loader.uppercase()
    } ?: "Не выбран"
    val safeRenderer = rendererLabel.takeIf {
        it.isNotBlank() && !it.contains("rust", true) && !it.contains("starling", true)
    } ?: "Автоматически"

    BoxWithConstraints(
        modifier = modifier.fillMaxSize().background(
            Brush.verticalGradient(listOf(Color(0xFF151A21), BLInk, Color(0xFF07090C)))
        )
    ) {
        val horizontalPadding = if (maxWidth < 360.dp) 13.dp else 17.dp
        Column(
            modifier = Modifier.fillMaxSize()
                .verticalScroll(rememberScrollState())
                .padding(start = horizontalPadding, end = horizontalPadding, top = 14.dp, bottom = 16.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(7.dp)
            ) {
                Surface(
                    modifier = Modifier.size(52.dp),
                    shape = RoundedCornerShape(13.dp),
                    color = BLAction,
                    border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.18f))
                ) {
                    Image(
                        painter = painterResource(com.israadev.nuxlauncher.R.drawable.bl_client_icon),
                        contentDescription = "BL-Client",
                        modifier = Modifier.fillMaxSize().padding(3.dp),
                        contentScale = ContentScale.Fit
                    )
                }
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Text("BL-CLIENT", color = BLWhite, fontSize = 17.sp,
                        fontWeight = FontWeight.Black, letterSpacing = 1.1.sp)
                    Text("MINECRAFT JAVA ДЛЯ ANDROID", color = BLMuted,
                        fontSize = 8.5.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.6.sp)
                }
                HomeSoundAction(soundEnabled) {
                    soundEnabled = !soundEnabled
                    BLSoundEffects.setEnabled(context, soundEnabled)
                }
                HomeHeaderAction("Справка") {
                    if (guideController != null) guideController.start() else onOpenHelp()
                }
                HomeHeaderAction("О клиенте", onOpenAbout)
            }

            Column(verticalArrangement = Arrangement.spacedBy(5.dp)) {
                Text("MINECRAFT JAVA", color = BLWhite, fontSize = 27.sp,
                    lineHeight = 31.sp, fontWeight = FontWeight.Black, letterSpacing = 0.25.sp)
                Text("Сборки, моды, управление и запуск — в одном приложении.",
                    color = BLMuted, fontSize = 13.sp, lineHeight = 19.sp)
            }

            Card(
                modifier = Modifier.fillMaxWidth()
                    .onGloballyPositioned { guideController?.capture("profile", it.boundsInRoot()) },
                shape = RoundedCornerShape(18.dp),
                colors = CardDefaults.cardColors(containerColor = BLSurface),
                border = androidx.compose.foundation.BorderStroke(1.dp, BLLine)
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth().padding(14.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    Surface(
                        modifier = Modifier.size(48.dp), shape = CircleShape, color = BLSurface2,
                        border = androidx.compose.foundation.BorderStroke(1.dp, BLLine)
                    ) {
                        Box(contentAlignment = Alignment.Center) {
                            Icon(Icons.Outlined.Person, "Профиль", tint = BLWhite, modifier = Modifier.size(25.dp))
                        }
                    }
                    Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                        Text("ПРОФИЛЬ ИГРОКА", color = BLMuted, fontSize = 10.sp,
                            fontWeight = FontWeight.Bold, letterSpacing = 0.8.sp)
                        Text(accountName, color = BLWhite, fontSize = 15.sp,
                            fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                        Text(accountDescription, color = BLMuted, fontSize = 11.sp,
                            maxLines = 2, overflow = TextOverflow.Ellipsis)
                    }
                    OutlinedButton(
                        onClick = { onNavigate("accounts") },
                        shape = RoundedCornerShape(11.dp),
                        border = androidx.compose.foundation.BorderStroke(1.dp, BLLine),
                        colors = ButtonDefaults.outlinedButtonColors(contentColor = BLWhite),
                        contentPadding = PaddingValues(horizontal = 10.dp, vertical = 9.dp)
                    ) { Text("АККАУНТЫ", fontSize = 10.sp, fontWeight = FontWeight.Bold) }
                }
            }

            Card(
                modifier = Modifier.fillMaxWidth()
                    .onGloballyPositioned { guideController?.capture("version", it.boundsInRoot()) },
                shape = RoundedCornerShape(18.dp),
                colors = CardDefaults.cardColors(containerColor = BLSurface),
                border = androidx.compose.foundation.BorderStroke(1.dp, BLLine)
            ) {
                Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Outlined.ViewList, null, tint = BLMuted, modifier = Modifier.size(18.dp))
                        Spacer(Modifier.width(8.dp))
                        Text("ВЫБРАННАЯ СБОРКА", color = BLMuted, fontSize = 10.sp,
                            fontWeight = FontWeight.Bold, letterSpacing = 0.8.sp)
                    }
                    Text(instance?.name ?: "Сборка не выбрана", color = BLWhite,
                        fontSize = 17.sp, fontWeight = FontWeight.Bold,
                        maxLines = 1, overflow = TextOverflow.Ellipsis)
                    Text(
                        instance?.let { "Minecraft ${it.mcVersion}  ·  $loaderLabel" }
                            ?: "Выбери готовую сборку или создай новую.",
                        color = BLMuted, fontSize = 12.sp, lineHeight = 17.sp
                    )
                    OutlinedButton(
                        onClick = onPickInstance,
                        modifier = Modifier.fillMaxWidth().height(44.dp),
                        shape = RoundedCornerShape(12.dp),
                        border = androidx.compose.foundation.BorderStroke(1.dp, BLLine),
                        colors = ButtonDefaults.outlinedButtonColors(
                            containerColor = BLSurface2, contentColor = BLWhite
                        )
                    ) { Text("ВЫБРАТЬ СБОРКУ", fontSize = 12.sp, fontWeight = FontWeight.Bold) }
                    if (instance != null) {
                        OutlinedButton(
                            onClick = onEditInstance,
                            modifier = Modifier.fillMaxWidth().height(42.dp),
                            shape = RoundedCornerShape(12.dp),
                            border = androidx.compose.foundation.BorderStroke(1.dp, BLLine),
                            colors = ButtonDefaults.outlinedButtonColors(contentColor = BLWhite)
                        ) { Text("НАСТРОИТЬ СБОРКУ", fontSize = 11.sp, fontWeight = FontWeight.Bold) }
                    }
                }
            }

            Button(
                onClick = onPlay,
                modifier = Modifier.fillMaxWidth().height(56.dp)
                    .onGloballyPositioned { guideController?.capture("play", it.boundsInRoot()) },
                shape = RoundedCornerShape(15.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = BLAction, contentColor = BLWhite,
                    disabledContainerColor = Color(0xFF22272E), disabledContentColor = BLMuted
                ),
                enabled = instance != null
            ) {
                Icon(Icons.Filled.PlayArrow, null, modifier = Modifier.size(23.dp))
                Spacer(Modifier.width(8.dp))
                Text(
                    when {
                        instance == null -> "СНАЧАЛА СОЗДАЙ СБОРКУ"
                        isReady -> "ИГРАТЬ"
                        else -> "СКАЧАТЬ И УСТАНОВИТЬ"
                    },
                    fontSize = 13.sp, fontWeight = FontWeight.Black, letterSpacing = 0.35.sp
                )
            }

            OutlinedButton(
                onClick = onCreateInstance,
                modifier = Modifier.fillMaxWidth().height(48.dp)
                    .onGloballyPositioned { guideController?.capture("create", it.boundsInRoot()) },
                shape = RoundedCornerShape(14.dp),
                border = androidx.compose.foundation.BorderStroke(1.dp, BLLine),
                colors = ButtonDefaults.outlinedButtonColors(containerColor = BLSurface, contentColor = BLWhite)
            ) {
                Icon(Icons.Filled.Add, null, modifier = Modifier.size(19.dp))
                Spacer(Modifier.width(8.dp))
                Text("СОЗДАТЬ НОВУЮ СБОРКУ", fontSize = 12.sp, fontWeight = FontWeight.Bold)
            }

            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                BLQuickCard(
                    modifier = Modifier.weight(1f)
                        .onGloballyPositioned { guideController?.capture("mods", it.boundsInRoot()) },
                    title = "МОДЫ И РЕСУРСЫ", subtitle = "Моды, текстуры и шейдеры",
                    icon = { Icon(Icons.Outlined.Extension, null, tint = BLWhite, modifier = Modifier.size(21.dp)) },
                    onClick = { onNavigate("mods") }
                )
                BLQuickCard(
                    modifier = Modifier.weight(1f)
                        .onGloballyPositioned { guideController?.capture("controls", it.boundsInRoot()) },
                    title = "УПРАВЛЕНИЕ", subtitle = "Кнопки и сенсор",
                    icon = { Icon(Icons.Outlined.Tune, null, tint = BLWhite, modifier = Modifier.size(21.dp)) },
                    onClick = { onNavigate("gui_editor") }
                )
            }

            Card(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(17.dp),
                colors = CardDefaults.cardColors(containerColor = Color(0xFF101419)),
                border = androidx.compose.foundation.BorderStroke(1.dp, BLLine)
            ) {
                Column(Modifier.padding(horizontal = 14.dp, vertical = 13.dp),
                    verticalArrangement = Arrangement.spacedBy(9.dp)) {
                    Text("ПАРАМЕТРЫ ЗАПУСКА", color = BLMuted, fontSize = 10.sp,
                        letterSpacing = 0.8.sp, fontWeight = FontWeight.Bold)
                    HomeInfoRow("Рендерер", safeRenderer)
                    HomeInfoRow("Версия", instance?.mcVersion ?: "Не выбрана")
                    HomeInfoRow("Статус", if (isReady) "Готово к запуску" else "Требуется установка")
                }
            }

            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("BL-CLIENT  /  ANDROID", color = BLMuted, fontSize = 9.sp,
                    fontWeight = FontWeight.Bold, letterSpacing = 0.7.sp)
                Spacer(Modifier.weight(1f))
                Text(appVersion, color = BLMuted, fontSize = 10.sp, fontWeight = FontWeight.Bold)
            }
        }
        guideController?.let { BLSpotlightGuideOverlay(it) }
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
