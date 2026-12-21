package com.israadev.nuxlauncher.ui.screens

import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.outlined.Extension
import androidx.compose.material.icons.outlined.HelpOutline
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
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontFamily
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
    val keptForCompatibility = showSkin to skinScale
    val pulse by rememberInfiniteTransition(label = "bl-home-pulse").animateFloat(
        initialValue = 0.30f,
        targetValue = 0.72f,
        animationSpec = infiniteRepeatable(tween(2400, easing = FastOutSlowInEasing)),
        label = "bl-home-pulse-value"
    )

    BoxWithConstraints(
        modifier = modifier
            .fillMaxSize()
            .background(
                Brush.linearGradient(
                    colors = listOf(Color(0xFF090A0C), Color(0xFF101216), Color(0xFF070809))
                )
            )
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
                    listOf(Color(0xB008090B), Color(0xC9080A0D), Color(0xED080A0C))
                )
            )
        )
        val compact = maxHeight < 390.dp || maxWidth < 720.dp
        val contentPad = if (compact) 14.dp else 24.dp

        Canvas(Modifier.fillMaxSize()) {
            val step = 42.dp.toPx()
            var x = 0f
            while (x < size.width) {
                drawLine(Color.White.copy(alpha = 0.025f), androidx.compose.ui.geometry.Offset(x, 0f),
                    androidx.compose.ui.geometry.Offset(x, size.height), 1f)
                x += step
            }
            var y = 0f
            while (y < size.height) {
                drawLine(Color.White.copy(alpha = 0.022f), androidx.compose.ui.geometry.Offset(0f, y),
                    androidx.compose.ui.geometry.Offset(size.width, y), 1f)
                y += step
            }
            drawCircle(
                color = Color.White.copy(alpha = 0.035f * pulse),
                radius = size.minDimension * 0.43f,
                center = androidx.compose.ui.geometry.Offset(size.width * 0.78f, size.height * 0.48f),
                style = Stroke(width = 1.4.dp.toPx())
            )
            drawCircle(
                color = Color.White.copy(alpha = 0.025f),
                radius = size.minDimension * 0.31f,
                center = androidx.compose.ui.geometry.Offset(size.width * 0.78f, size.height * 0.48f),
                style = Stroke(width = 1.dp.toPx())
            )
        }

        Row(
            modifier = Modifier
                .fillMaxSize()
                .padding(start = startInset + contentPad, end = endInset + contentPad, top = contentPad, bottom = contentPad),
            horizontalArrangement = Arrangement.spacedBy(if (compact) 12.dp else 20.dp)
        ) {
            Column(
                modifier = Modifier.weight(1.18f).fillMaxHeight(),
                verticalArrangement = Arrangement.spacedBy(if (compact) 9.dp else 13.dp)
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Surface(
                        modifier = Modifier.size(if (compact) 40.dp else 48.dp),
                        shape = RoundedCornerShape(13.dp),
                        color = BLWhite
                    ) {
                        Box(contentAlignment = Alignment.Center) {
                            Image(
                                painter = painterResource(R.drawable.bl_client_icon),
                                contentDescription = "BL-Client",
                                contentScale = ContentScale.Fit,
                                modifier = Modifier.fillMaxSize().padding(4.dp)
                            )
                        }
                    }
                    Spacer(Modifier.width(11.dp))
                    Column(Modifier.weight(1f)) {
                        Text("BL-CLIENT", color = BLWhite, fontSize = if (compact) 18.sp else 21.sp,
                            fontWeight = FontWeight.Black, letterSpacing = 1.5.sp)
                        Text("MINECRAFT JAVA EDITION", color = BLMuted, fontSize = 9.sp,
                            fontWeight = FontWeight.Bold, letterSpacing = 2.sp)
                    }
                    SmallTopAction("?", "Помощь", onOpenHelp)
                    Spacer(Modifier.width(7.dp))
                    SmallTopAction("i", "О проекте и лицензиях", onOpenAbout)
                }

                Column(Modifier.weight(1f), verticalArrangement = Arrangement.Center) {
                    Text("ТВОЯ ИГРА.", color = BLWhite, fontSize = if (compact) 28.sp else 36.sp,
                        fontWeight = FontWeight.Black, letterSpacing = 1.2.sp, lineHeight = if (compact) 30.sp else 38.sp)
                    Text("ТВОИ ПРАВИЛА.", color = Color(0xFFB7BBC2), fontSize = if (compact) 28.sp else 36.sp,
                        fontWeight = FontWeight.Black, letterSpacing = 1.2.sp, lineHeight = if (compact) 30.sp else 38.sp)
                    Spacer(Modifier.height(6.dp))
                    Text("Собирай сборки, настраивай управление и запускай Minecraft.",
                        color = BLMuted, fontSize = if (compact) 11.sp else 13.sp, maxLines = 2,
                        overflow = TextOverflow.Ellipsis)
                }

                Card(
                    modifier = Modifier.fillMaxWidth().clickable { onPickInstance() },
                    shape = RoundedCornerShape(20.dp),
                    colors = CardDefaults.cardColors(containerColor = BLSurface),
                    border = androidx.compose.foundation.BorderStroke(1.dp, BLLine)
                ) {
                    Row(
                        modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = if (compact) 12.dp else 16.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Surface(shape = RoundedCornerShape(12.dp), color = BLSurface2, modifier = Modifier.size(42.dp)) {
                            Box(contentAlignment = Alignment.Center) {
                                Icon(Icons.Outlined.ViewList, contentDescription = null, tint = BLWhite, modifier = Modifier.size(22.dp))
                            }
                        }
                        Spacer(Modifier.width(12.dp))
                        Column(Modifier.weight(1f)) {
                            Text("АКТИВНАЯ СБОРКА", color = BLMuted, fontSize = 9.sp,
                                letterSpacing = 1.6.sp, fontWeight = FontWeight.Bold)
                            Text(instance?.name ?: "Сборка не выбрана", color = BLWhite, fontSize = 16.sp,
                                fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                            Text(
                                instance?.let { "Minecraft ${it.mcVersion}  •  ${it.loader.uppercase()}" } ?: "Создай первую сборку Minecraft Java",
                                color = BLMuted, fontSize = 10.sp, maxLines = 1, overflow = TextOverflow.Ellipsis
                            )
                        }
                        Text("ВЫБРАТЬ  ›", color = BLWhite, fontSize = 10.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.6.sp)
                    }
                }

                Row(horizontalArrangement = Arrangement.spacedBy(9.dp), verticalAlignment = Alignment.CenterVertically) {
                    Button(
                        onClick = onPlay,
                        modifier = Modifier.weight(1f).height(if (compact) 48.dp else 54.dp),
                        shape = RoundedCornerShape(14.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = BLWhite, contentColor = BLInk),
                        enabled = instance != null
                    ) {
                        Icon(Icons.Filled.PlayArrow, contentDescription = null, modifier = Modifier.size(22.dp))
                        Spacer(Modifier.width(8.dp))
                        Text(if (isReady) "ИГРАТЬ" else "УСТАНОВИТЬ ИГРУ",
                            fontSize = if (compact) 12.sp else 14.sp, fontWeight = FontWeight.Black, letterSpacing = 1.sp)
                    }
                    OutlinedButton(
                        onClick = onCreateInstance,
                        modifier = Modifier.height(if (compact) 48.dp else 54.dp),
                        shape = RoundedCornerShape(14.dp),
                        border = androidx.compose.foundation.BorderStroke(1.dp, BLLine),
                        colors = ButtonDefaults.outlinedButtonColors(contentColor = BLWhite)
                    ) {
                        Icon(Icons.Filled.Add, contentDescription = null, modifier = Modifier.size(19.dp))
                        Spacer(Modifier.width(5.dp))
                        Text("НОВАЯ СБОРКА", fontSize = 10.sp, fontWeight = FontWeight.Bold)
                    }
                }

                BLNavigationBar(onNavigate = onNavigate, compact = compact)
            }

            Column(
                modifier = Modifier.weight(0.82f).fillMaxHeight(),
                verticalArrangement = Arrangement.spacedBy(if (compact) 9.dp else 13.dp)
            ) {
                Card(
                    modifier = Modifier.fillMaxWidth().weight(1f),
                    shape = RoundedCornerShape(22.dp),
                    colors = CardDefaults.cardColors(containerColor = BLSurface.copy(alpha = 0.94f)),
                    border = androidx.compose.foundation.BorderStroke(1.dp, BLLine)
                ) {
                    Column(Modifier.fillMaxSize().padding(if (compact) 14.dp else 18.dp),
                        verticalArrangement = Arrangement.SpaceBetween) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text("ПРОФИЛЬ", color = BLMuted, fontSize = 10.sp, letterSpacing = 1.8.sp,
                                fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
                            Surface(shape = CircleShape, color = if (account == null) BLSurface2 else Color(0xFF292D33)) {
                                Text(if (account == null) "НЕ ВОШЁЛ" else "АКТИВЕН", color = BLWhite,
                                    modifier = Modifier.padding(horizontal = 9.dp, vertical = 5.dp),
                                    fontSize = 8.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.sp)
                            }
                        }
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Surface(shape = RoundedCornerShape(15.dp), color = BLSurface2, modifier = Modifier.size(52.dp)) {
                                Box(contentAlignment = Alignment.Center) {
                                    Icon(Icons.Outlined.Person, contentDescription = null, tint = BLWhite, modifier = Modifier.size(27.dp))
                                }
                            }
                            Spacer(Modifier.width(12.dp))
                            Column(Modifier.weight(1f)) {
                                Text(account?.username ?: "Гость", color = BLWhite, fontWeight = FontWeight.Bold,
                                    fontSize = 18.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                                Text(account?.let { if (it.isOffline) "Офлайн-профиль" else "Аккаунт Minecraft" } ?: "Войди или создай профиль",
                                    color = BLMuted, fontSize = 10.sp)
                            }
                        }
                        OutlinedButton(
                            onClick = { onNavigate("accounts") },
                            modifier = Modifier.fillMaxWidth().height(if (compact) 38.dp else 42.dp),
                            shape = RoundedCornerShape(12.dp),
                            border = androidx.compose.foundation.BorderStroke(1.dp, BLLine),
                            colors = ButtonDefaults.outlinedButtonColors(contentColor = BLWhite)
                        ) {
                            Icon(Icons.Outlined.Person, contentDescription = null, modifier = Modifier.size(17.dp))
                            Spacer(Modifier.width(7.dp))
                            Text("УПРАВЛЕНИЕ АККАУНТОМ", fontSize = 10.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.7.sp)
                        }
                    }
                }

                Row(horizontalArrangement = Arrangement.spacedBy(9.dp), modifier = Modifier.fillMaxWidth()) {
                    BLQuickCard(
                        modifier = Modifier.weight(1f),
                        title = "МОДЫ",
                        subtitle = "Fabric • Forge • NeoForge",
                        icon = { Icon(Icons.Outlined.Extension, null, tint = BLWhite, modifier = Modifier.size(19.dp)) },
                        onClick = { onNavigate("mods") }
                    )
                    BLQuickCard(
                        modifier = Modifier.weight(1f),
                        title = "УПРАВЛЕНИЕ",
                        subtitle = "Сенсорные кнопки",
                        icon = { Icon(Icons.Outlined.Tune, null, tint = BLWhite, modifier = Modifier.size(19.dp)) },
                        onClick = { onNavigate("gui_editor") }
                    )
                }

                Card(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(18.dp),
                    colors = CardDefaults.cardColors(containerColor = Color(0xFF0F1114)),
                    border = androidx.compose.foundation.BorderStroke(1.dp, BLLine)
                ) {
                    Column(Modifier.padding(horizontal = 14.dp, vertical = if (compact) 9.dp else 12.dp)) {
                        Text("КОНФИГУРАЦИЯ", color = BLMuted, fontSize = 9.sp, letterSpacing = 1.6.sp,
                            fontWeight = FontWeight.Bold)
                        Spacer(Modifier.height(5.dp))
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text("Рендерер", color = BLMuted, fontSize = 11.sp, modifier = Modifier.weight(1f))
                            Text(rendererLabel, color = BLWhite, fontSize = 11.sp, fontWeight = FontWeight.SemiBold)
                        }
                        Spacer(Modifier.height(3.dp))
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text("Minecraft", color = BLMuted, fontSize = 11.sp, modifier = Modifier.weight(1f))
                            Text(instance?.mcVersion ?: "Не выбрана", color = BLWhite, fontSize = 11.sp, fontWeight = FontWeight.SemiBold)
                        }
                        Spacer(Modifier.height(3.dp))
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text("Состояние", color = BLMuted, fontSize = 11.sp, modifier = Modifier.weight(1f))
                            Text(if (isReady) "ГОТОВА К ЗАПУСКУ" else "НУЖНА УСТАНОВКА",
                                color = BLWhite, fontSize = 9.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.5.sp)
                        }
                    }
                }

                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                    OutlinedButton(
                        onClick = onEditInstance,
                        modifier = Modifier.weight(1f).height(40.dp),
                        shape = RoundedCornerShape(12.dp),
                        border = androidx.compose.foundation.BorderStroke(1.dp, BLLine),
                        colors = ButtonDefaults.outlinedButtonColors(contentColor = BLWhite),
                        enabled = instance != null
                    ) {
                        Text("НАСТРОЙКИ СБОРКИ", fontSize = 9.sp, fontWeight = FontWeight.Bold)
                    }
                    OutlinedButton(
                        onClick = { onNavigate("settings") },
                        modifier = Modifier.size(width = 46.dp, height = 40.dp),
                        shape = RoundedCornerShape(12.dp),
                        border = androidx.compose.foundation.BorderStroke(1.dp, BLLine),
                        colors = ButtonDefaults.outlinedButtonColors(contentColor = BLWhite)
                    ) {
                        Icon(Icons.Outlined.Settings, contentDescription = "Настройки", modifier = Modifier.size(18.dp))
                    }
                }
            }
        }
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
private fun BLNavigationBar(onNavigate: (String) -> Unit, compact: Boolean) {
    Row(
        modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(15.dp))
            .background(BLSurface.copy(alpha = 0.94f))
            .border(1.dp, BLLine, RoundedCornerShape(15.dp))
            .padding(horizontal = 5.dp, vertical = 5.dp),
        horizontalArrangement = Arrangement.spacedBy(4.dp)
    ) {
        BLNavItem("ГЛАВНАЯ", "home", Icons.Outlined.ViewList, Modifier.weight(1f), compact) { }
        BLNavItem("МОДЫ", "mods", Icons.Outlined.Extension, Modifier.weight(1f), compact) { onNavigate("mods") }
        BLNavItem("АККАУНТЫ", "accounts", Icons.Outlined.Person, Modifier.weight(1f), compact) { onNavigate("accounts") }
        BLNavItem("НАСТРОЙКИ", "settings", Icons.Outlined.Settings, Modifier.weight(1f), compact) { onNavigate("settings") }
    }
}

@Composable
private fun BLNavItem(
    title: String,
    route: String,
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    modifier: Modifier,
    compact: Boolean,
    onClick: () -> Unit
) {
    Column(
        modifier = modifier.height(if (compact) 42.dp else 48.dp)
            .clip(RoundedCornerShape(11.dp))
            .background(if (route == "home") Color(0xFF292D33) else Color.Transparent)
            .clickable(onClick = onClick),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center
    ) {
        Icon(icon, contentDescription = title, tint = BLWhite, modifier = Modifier.size(if (compact) 15.dp else 18.dp))
        Spacer(Modifier.height(2.dp))
        Text(title, color = if (route == "home") BLWhite else BLMuted,
            fontSize = if (compact) 7.sp else 8.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.5.sp)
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
        modifier = modifier.clip(RoundedCornerShape(17.dp))
            .background(BLSurface)
            .border(1.dp, BLLine, RoundedCornerShape(17.dp))
            .clickable(onClick = onClick)
            .padding(12.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        icon()
        Text(title, color = BLWhite, fontWeight = FontWeight.Black, fontSize = 12.sp, letterSpacing = 0.8.sp)
        Text(subtitle, color = BLMuted, fontSize = 9.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}
