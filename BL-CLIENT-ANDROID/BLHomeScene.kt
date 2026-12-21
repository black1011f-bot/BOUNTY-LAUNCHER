package com.israadev.nuxlauncher.ui.screens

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
import androidx.compose.material.icons.outlined.HelpOutline
import androidx.compose.material.icons.outlined.Info
import androidx.compose.material.icons.outlined.Person
import androidx.compose.material.icons.outlined.Settings
import androidx.compose.material.icons.outlined.Tune
import androidx.compose.material.icons.outlined.ViewList
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.layout.boundsInRoot
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.R
import com.israadev.nuxlauncher.core.models.Instance
import com.israadev.nuxlauncher.core.models.UserAccount

private val BLInk = Color(0xFF08090B)
private val BLSurface = Color(0xFF121418)
private val BLSurface2 = Color(0xFF1A1D22)
private val BLLine = Color(0xFF30343B)
private val BLWhite = Color(0xFFF4F5F7)
private val BLMuted = Color(0xFF9A9FA8)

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
    val keptForCompatibility = Triple(showSkin, skinScale, startInset)
    val context = LocalContext.current
    val appVersion = remember(context) {
        runCatching {
            context.packageManager.getPackageInfo(context.packageName, 0).versionName
        }.getOrNull()?.let { "v$it" } ?: "BL-CLIENT"
    }
    val guideController = LocalBLGuideController.current
    val previewAccount = account ?: remember { UserAccount(username = "Steve") }

    BoxWithConstraints(
        modifier = modifier.fillMaxSize().background(BLInk)
    ) {
        Image(
            painter = painterResource(R.drawable.bl_minecraft_world),
            contentDescription = null,
            modifier = Modifier.fillMaxSize(),
            contentScale = ContentScale.Crop
        )
        Box(
            Modifier.fillMaxSize().background(
                Brush.verticalGradient(
                    listOf(Color(0xC808090B), Color(0xE508090B), Color(0xF508090B))
                )
            )
        )
        val horizontalPadding = if (maxWidth < 380.dp) 13.dp else 17.dp
        Column(
            modifier = Modifier.fillMaxSize()
                .verticalScroll(rememberScrollState())
                .padding(start = horizontalPadding, end = horizontalPadding, top = 14.dp, bottom = 14.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Surface(
                    modifier = Modifier.size(39.dp),
                    shape = RoundedCornerShape(12.dp),
                    color = BLWhite
                ) {
                    Image(
                        painter = painterResource(R.drawable.bl_client_icon),
                        contentDescription = "BL-Client",
                        contentScale = ContentScale.Fit,
                        modifier = Modifier.fillMaxSize().padding(3.dp)
                    )
                }
                Spacer(Modifier.width(10.dp))
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Text("BL-CLIENT", color = BLWhite, fontSize = 19.sp,
                        fontWeight = FontWeight.Black, letterSpacing = 1.4.sp)
                    Text("MINECRAFT JAVA EDITION", color = BLMuted, fontSize = 8.sp,
                        fontWeight = FontWeight.Bold, letterSpacing = 1.5.sp)
                }
                SmallTopAction("?", "Справка") {
                    if (guideController != null) guideController.start() else onOpenHelp()
                }
                Spacer(Modifier.width(7.dp))
                SmallTopAction("i", "О BL-Client", onOpenAbout)
            }

            Column(verticalArrangement = Arrangement.spacedBy(3.dp)) {
                Text("ТВОЯ ИГРА.", color = BLWhite, fontSize = 29.sp,
                    fontWeight = FontWeight.Black, letterSpacing = 0.8.sp, lineHeight = 32.sp)
                Text("ТВОИ ПРАВИЛА.", color = Color(0xFFD4D8DE), fontSize = 29.sp,
                    fontWeight = FontWeight.Black, letterSpacing = 0.8.sp, lineHeight = 32.sp)
                Text("Собирай версии, настраивай управление и играй в Minecraft Java.",
                    color = BLMuted, fontSize = 11.sp, lineHeight = 16.sp)
            }

            Card(
                modifier = Modifier.fillMaxWidth()
                    .onGloballyPositioned { guideController?.capture("profile", it.boundsInRoot()) },
                shape = RoundedCornerShape(20.dp),
                colors = CardDefaults.cardColors(containerColor = BLSurface.copy(alpha = 0.97f)),
                border = androidx.compose.foundation.BorderStroke(1.dp, BLLine)
            ) {
                Column(
                    Modifier.fillMaxWidth().padding(13.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text("ПРОФИЛЬ ИГРОКА", color = BLMuted, fontSize = 9.sp,
                            fontWeight = FontWeight.Bold, letterSpacing = 1.3.sp,
                            modifier = Modifier.weight(1f))
                        Surface(shape = CircleShape, color = BLSurface2) {
                            Text(if (account == null) "ГОСТЬ" else "АКТИВЕН",
                                color = BLWhite, modifier = Modifier.padding(horizontal = 9.dp, vertical = 4.dp),
                                fontSize = 8.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.5.sp)
                        }
                    }
                    Box(
                        Modifier.fillMaxWidth().height(166.dp),
                        contentAlignment = Alignment.Center
                    ) {
                        AccountSkinPreview(
                            account = previewAccount,
                            modifier = Modifier.fillMaxSize(),
                            forHome = true,
                            scale = 0.88f
                        )
                        Text(
                            "ПОВЕРНИ ПАЛЬЦЕМ · 360°",
                            modifier = Modifier.align(Alignment.BottomCenter)
                                .clip(RoundedCornerShape(6.dp))
                                .background(Color(0xC808090B))
                                .padding(horizontal = 8.dp, vertical = 4.dp),
                            color = Color(0xFFD4D9E1), fontSize = 7.sp,
                            fontWeight = FontWeight.Bold, letterSpacing = 0.5.sp
                        )
                    }
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                            Text(account?.username ?: "Гость", color = BLWhite,
                                fontWeight = FontWeight.Bold, fontSize = 14.sp,
                                maxLines = 1, overflow = TextOverflow.Ellipsis)
                            Text(account?.let { if (it.isOffline) "Офлайн-профиль" else "Аккаунт Minecraft" }
                                ?: "Добавь аккаунт и свой скин", color = BLMuted, fontSize = 9.sp)
                        }
                        OutlinedButton(
                            onClick = { onNavigate("accounts") },
                            shape = RoundedCornerShape(11.dp),
                            border = androidx.compose.foundation.BorderStroke(1.dp, BLLine),
                            colors = ButtonDefaults.outlinedButtonColors(contentColor = BLWhite),
                            contentPadding = PaddingValues(horizontal = 11.dp, vertical = 7.dp)
                        ) {
                            Icon(Icons.Outlined.Person, null, modifier = Modifier.size(15.dp))
                            Spacer(Modifier.width(5.dp))
                            Text("ПРОФИЛЬ", fontSize = 9.sp, fontWeight = FontWeight.Bold)
                        }
                    }
                }
            }

            Card(
                modifier = Modifier.fillMaxWidth()
                    .onGloballyPositioned { guideController?.capture("version", it.boundsInRoot()) }
                    .clickable { onPickInstance() },
                shape = RoundedCornerShape(17.dp),
                colors = CardDefaults.cardColors(containerColor = BLSurface),
                border = androidx.compose.foundation.BorderStroke(1.dp, BLLine)
            ) {
                Row(
                    Modifier.fillMaxWidth().padding(horizontal = 13.dp, vertical = 13.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Surface(shape = RoundedCornerShape(11.dp), color = BLSurface2,
                        modifier = Modifier.size(39.dp)) {
                        Box(contentAlignment = Alignment.Center) {
                            Icon(Icons.Outlined.ViewList, null, tint = BLWhite, modifier = Modifier.size(21.dp))
                        }
                    }
                    Spacer(Modifier.width(10.dp))
                    Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                        Text("ВЫБРАННАЯ СБОРКА", color = BLMuted, fontSize = 8.sp,
                            letterSpacing = 1.3.sp, fontWeight = FontWeight.Bold)
                        Text(instance?.name ?: "Сборка не выбрана", color = BLWhite,
                            fontSize = 14.sp, fontWeight = FontWeight.Bold,
                            maxLines = 1, overflow = TextOverflow.Ellipsis)
                        Text(
                            instance?.let { "Minecraft ${it.mcVersion}  ·  ${it.loader.uppercase()}" }
                                ?: "Создай первую сборку Minecraft Java",
                            color = BLMuted, fontSize = 9.sp,
                            maxLines = 1, overflow = TextOverflow.Ellipsis
                        )
                    }
                    Text("›", color = BLWhite, fontSize = 24.sp, fontWeight = FontWeight.Light)
                }
            }

            Button(
                onClick = onPlay,
                modifier = Modifier.fillMaxWidth().height(54.dp)
                    .onGloballyPositioned { guideController?.capture("play", it.boundsInRoot()) },
                shape = RoundedCornerShape(15.dp),
                colors = ButtonDefaults.buttonColors(containerColor = BLWhite, contentColor = BLInk),
                enabled = instance != null
            ) {
                Icon(Icons.Filled.PlayArrow, null, modifier = Modifier.size(22.dp))
                Spacer(Modifier.width(8.dp))
                Text(if (isReady) "ИГРАТЬ" else "УСТАНОВИТЬ ИГРУ",
                    fontSize = 14.sp, fontWeight = FontWeight.Black, letterSpacing = 1.sp)
            }

            OutlinedButton(
                onClick = onCreateInstance,
                modifier = Modifier.fillMaxWidth().height(46.dp)
                    .onGloballyPositioned { guideController?.capture("create", it.boundsInRoot()) },
                shape = RoundedCornerShape(14.dp),
                border = androidx.compose.foundation.BorderStroke(1.dp, BLLine),
                colors = ButtonDefaults.outlinedButtonColors(contentColor = BLWhite)
            ) {
                Icon(Icons.Filled.Add, null, modifier = Modifier.size(18.dp))
                Spacer(Modifier.width(7.dp))
                Text("НОВАЯ СБОРКА", fontSize = 10.sp, fontWeight = FontWeight.Bold)
            }

            Row(horizontalArrangement = Arrangement.spacedBy(9.dp), modifier = Modifier.fillMaxWidth()) {
                BLQuickCard(
                    modifier = Modifier.weight(1f)
                        .onGloballyPositioned { guideController?.capture("mods", it.boundsInRoot()) },
                    title = "МОДЫ",
                    subtitle = "Моды и ресурсы",
                    icon = { Icon(Icons.Outlined.Extension, null, tint = BLWhite, modifier = Modifier.size(19.dp)) },
                    onClick = { onNavigate("mods") }
                )
                BLQuickCard(
                    modifier = Modifier.weight(1f)
                        .onGloballyPositioned { guideController?.capture("controls", it.boundsInRoot()) },
                    title = "УПРАВЛЕНИЕ",
                    subtitle = "Сенсор и кнопки",
                    icon = { Icon(Icons.Outlined.Tune, null, tint = BLWhite, modifier = Modifier.size(19.dp)) },
                    onClick = { onNavigate("gui_editor") }
                )
            }

            Card(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(16.dp),
                colors = CardDefaults.cardColors(containerColor = Color(0xFF101216)),
                border = androidx.compose.foundation.BorderStroke(1.dp, BLLine)
            ) {
                Column(Modifier.padding(horizontal = 13.dp, vertical = 11.dp),
                    verticalArrangement = Arrangement.spacedBy(5.dp)) {
                    Text("ПАРАМЕТРЫ ЗАПУСКА", color = BLMuted, fontSize = 8.sp,
                        letterSpacing = 1.3.sp, fontWeight = FontWeight.Bold)
                    HomeInfoRow("Рендерер", rendererLabel)
                    HomeInfoRow("Версия", instance?.mcVersion ?: "Не выбрана")
                    HomeInfoRow("Статус", if (isReady) "Готово к запуску" else "Требуется установка")
                }
            }

            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("BL-CLIENT  /  ANDROID", color = BLMuted, fontSize = 8.sp,
                    fontWeight = FontWeight.Bold, letterSpacing = 1.2.sp)
                Spacer(Modifier.weight(1f))
                Text(appVersion, color = BLMuted, fontSize = 8.sp, fontWeight = FontWeight.Bold)
            }
        }
        guideController?.let { BLSpotlightGuideOverlay(it) }
    }
}

@Composable
private fun HomeInfoRow(label: String, value: String) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text(label, color = BLMuted, fontSize = 10.sp, modifier = Modifier.weight(1f))
        Text(value, color = BLWhite, fontSize = 10.sp, fontWeight = FontWeight.SemiBold,
            maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

@Composable
private fun SmallTopAction(label: String, description: String, onClick: () -> Unit) {
    Surface(
        modifier = Modifier.size(34.dp).clickable(onClick = onClick),
        color = BLSurface2,
        shape = RoundedCornerShape(11.dp),
        border = androidx.compose.foundation.BorderStroke(1.dp, BLLine)
    ) {
        Box(contentAlignment = Alignment.Center) {
            Text(label, color = BLWhite, fontWeight = FontWeight.Bold, fontSize = 15.sp)
        }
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
        modifier = modifier.clip(RoundedCornerShape(16.dp))
            .background(BLSurface)
            .border(1.dp, BLLine, RoundedCornerShape(16.dp))
            .clickable(onClick = onClick)
            .padding(12.dp),
        verticalArrangement = Arrangement.spacedBy(7.dp)
    ) {
        icon()
        Text(title, color = BLWhite, fontWeight = FontWeight.Black, fontSize = 11.sp, letterSpacing = 0.6.sp)
        Text(subtitle, color = BLMuted, fontSize = 8.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}
