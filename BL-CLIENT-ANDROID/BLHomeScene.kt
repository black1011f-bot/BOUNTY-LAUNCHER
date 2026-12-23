package com.israadev.nuxlauncher.ui.screens

import com.israadev.nuxlauncher.ui.components.BLSoundEffects

import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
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
import androidx.compose.material.icons.outlined.VolumeOff
import androidx.compose.material.icons.outlined.VolumeUp
import androidx.compose.material3.Icon
import androidx.compose.material3.Surface
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.blur
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.layout.boundsInRoot
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.ui.res.painterResource
import com.israadev.nuxlauncher.core.models.Instance
import com.israadev.nuxlauncher.core.models.UserAccount
import kotlinx.coroutines.yield
import kotlin.math.abs

private val BLGlassInk = Color.Black
private val BLGlassWhite = Color.White
private val BLGlassMuted = Color(0xFFD8D8D8)
private val BLGlassLine = Color.White.copy(alpha = 0.20f)
private val BLGlassFill = Color.White.copy(alpha = 0.055f)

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
            .getOrNull()?.let { "Версия " + it } ?: "BOUNTY CLIENT"
    }
    val guideController = LocalBLGuideController.current
    val accountName = account?.username ?: "Гость"
    val accountDescription = when {
        account == null -> "Добавь аккаунт для входа в игру"
        account.isOffline -> "Локальный профиль"
        else -> "Аккаунт Minecraft подключён"
    }
    val loader = if (legacyBuild) "НЕ ПОДДЕРЖИВАЕТСЯ" else instance?.let {
        if (it.loader.contains("rust", true) || it.loader.contains("starling", true) ||
            it.loader.contains("horizon", true)) "Устаревшая сборка"
        else it.loader.uppercase()
    } ?: "Не выбран"
    val renderer = rendererLabel.takeIf {
        it.isNotBlank() && !it.contains("rust", true) && !it.contains("starling", true)
    } ?: "Автоматически"
    val wideScroll = rememberScrollState()
    val density = LocalDensity.current

    BoxWithConstraints(modifier.fillMaxSize().background(Color.Black)) {
        // Мягкие размытые блики создают глубину под полупрозрачными стеклянными карточками.
        Box(Modifier.fillMaxSize()) {
            Box(
                Modifier.align(Alignment.TopEnd).offset(x = 75.dp, y = (-95).dp)
                    .size(330.dp).blur(90.dp)
                    .background(Color.White.copy(alpha = 0.075f), CircleShape)
            )
            Box(
                Modifier.align(Alignment.BottomStart).offset(x = (-95).dp, y = 85.dp)
                    .size(280.dp).blur(85.dp)
                    .background(Color.White.copy(alpha = 0.045f), CircleShape)
            )
        }

        LaunchedEffect(guideController?.visible, guideController?.index, maxWidth, maxHeight) {
            if (guideController?.visible == true && maxWidth >= 620.dp) {
                yield()
                val targetId = guideController.steps.getOrNull(guideController.index)?.target
                val rect = targetId?.let { guideController.targets[it] }
                if (rect != null) {
                    val topLimit = with(density) { 62.dp.toPx() }
                    val bottomLimit = with(density) { (maxHeight - 210.dp).toPx() }
                    val delta = when {
                        rect.top < topLimit -> rect.top - topLimit
                        rect.bottom > bottomLimit -> rect.bottom - bottomLimit
                        else -> 0f
                    }
                    if (abs(delta) > 12f) {
                        val target = (wideScroll.value + delta).toInt().coerceIn(0, wideScroll.maxValue)
                        wideScroll.animateScrollTo(target)
                    }
                }
            }
        }

        if (maxWidth >= 620.dp) {
            Row(
                Modifier.fillMaxSize().padding(horizontal = 20.dp, vertical = 17.dp),
                horizontalArrangement = Arrangement.spacedBy(16.dp)
            ) {
                BLGlassPanel(
                    modifier = Modifier.weight(0.91f).fillMaxHeight(),
                    radius = 24.dp
                ) {
                    Column(
                        Modifier.fillMaxSize().padding(19.dp),
                        verticalArrangement = Arrangement.spacedBy(16.dp)
                    ) {
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(12.dp)
                        ) {
                            Image(
                                painter = painterResource(com.israadev.nuxlauncher.R.drawable.bl_client_icon),
                                contentDescription = "Значок BOUNTY CLIENT",
                                modifier = Modifier.size(52.dp),
                                contentScale = ContentScale.Fit
                            )
                            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                                Text("BOUNTY CLIENT", color = BLGlassWhite, fontSize = 18.sp,
                                    fontWeight = FontWeight.ExtraBold, letterSpacing = 0.35.sp)
                                Text("КЛИЕНТ MINECRAFT JAVA", color = BLGlassMuted,
                                    fontSize = 9.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.9.sp)
                            }
                        }
                        Box(Modifier.fillMaxWidth().height(1.dp).background(BLGlassWhite.copy(alpha = 0.18f)))
                        Column(verticalArrangement = Arrangement.spacedBy(5.dp)) {
                            Text("ТВОЯ ИГРА.", color = BLGlassWhite, fontSize = 29.sp,
                                lineHeight = 33.sp, fontWeight = FontWeight.ExtraBold)
                            Text("ТВОИ ПРАВИЛА.", color = BLGlassWhite, fontSize = 29.sp,
                                lineHeight = 33.sp, fontWeight = FontWeight.ExtraBold)
                            Text("Всё необходимое для Minecraft Java — в одном месте.",
                                color = BLGlassMuted, fontSize = 12.sp, lineHeight = 18.sp)
                        }
                        BLGlassPanel(
                            modifier = Modifier.fillMaxWidth()
                                .onGloballyPositioned { guideController?.capture("profile", it.boundsInRoot()) },
                            radius = 18.dp,
                            intensity = 0.8f
                        ) {
                            Row(
                                Modifier.fillMaxWidth().padding(13.dp),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(10.dp)
                            ) {
                                Surface(
                                    modifier = Modifier.size(42.dp),
                                    shape = CircleShape,
                                    color = Color.White.copy(alpha = 0.09f),
                                    border = androidx.compose.foundation.BorderStroke(1.dp, BLGlassLine)
                                ) {
                                    Box(contentAlignment = Alignment.Center) {
                                        Icon(Icons.Outlined.Person, "Профиль", tint = BLGlassWhite,
                                            modifier = Modifier.size(22.dp))
                                    }
                                }
                                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                                    Text("ИГРОК", color = BLGlassMuted, fontSize = 9.sp,
                                        fontWeight = FontWeight.Bold, letterSpacing = 0.9.sp)
                                    Text(accountName, color = BLGlassWhite, fontSize = 14.sp,
                                        fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                                    Text(accountDescription, color = BLGlassMuted, fontSize = 10.sp,
                                        maxLines = 2, overflow = TextOverflow.Ellipsis)
                                }
                                HomeHeaderAction("АККАУНТЫ") { onNavigate("accounts") }
                            }
                        }
                        Spacer(Modifier.weight(1f))
                        Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                            HomeSoundAction(soundEnabled) {
                                soundEnabled = !soundEnabled
                                BLSoundEffects.setEnabled(context, soundEnabled)
                            }
                            HomeHeaderAction("ПОДСКАЗКА") {
                                if (guideController != null) guideController.start() else onOpenHelp()
                            }
                            HomeHeaderAction("О КЛИЕНТЕ", onOpenAbout)
                        }
                        Text(appVersion, color = BLGlassMuted, fontSize = 10.sp, fontWeight = FontWeight.Medium)
                    }
                }

                Column(
                    Modifier.weight(1.34f).fillMaxHeight().verticalScroll(wideScroll),
                    verticalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    Row(
                        Modifier.fillMaxWidth().padding(horizontal = 3.dp, vertical = 2.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                            Text("ГЛАВНАЯ", color = BLGlassMuted, fontSize = 10.sp,
                                fontWeight = FontWeight.Bold, letterSpacing = 1.4.sp)
                            Text("Подготовься к игре", color = BLGlassWhite, fontSize = 23.sp,
                                fontWeight = FontWeight.ExtraBold)
                        }
                        Text("ИЗДАНИЕ JAVA", color = BLGlassMuted, fontSize = 9.sp,
                            fontWeight = FontWeight.Bold, letterSpacing = 0.9.sp)
                    }

                    BLGlassPanel(
                        modifier = Modifier.fillMaxWidth()
                            .onGloballyPositioned { guideController?.capture("version", it.boundsInRoot()) },
                        radius = 21.dp
                    ) {
                        Column(Modifier.fillMaxWidth().padding(17.dp),
                            verticalArrangement = Arrangement.spacedBy(11.dp)) {
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Icon(Icons.Outlined.ViewList, null, tint = BLGlassMuted,
                                    modifier = Modifier.size(18.dp))
                                Spacer(Modifier.width(8.dp))
                                Text("ВЫБРАННАЯ СБОРКА", color = BLGlassMuted,
                                    fontSize = 10.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.sp)
                            }
                            Text(if (legacyBuild) "Старая сборка" else instance?.name ?: "Сборка не выбрана", color = BLGlassWhite,
                                fontSize = 20.sp, fontWeight = FontWeight.Bold,
                                maxLines = 1, overflow = TextOverflow.Ellipsis)
                            Text(
                                if (legacyBuild) "Эта сборка больше не поддерживается. Создай новую."
                                else instance?.let { "Minecraft " + it.mcVersion + " • " + loader }
                                    ?: "Выбери готовую сборку или создай новую.",
                                color = BLGlassMuted, fontSize = 12.sp, lineHeight = 17.sp
                            )
                            Row(horizontalArrangement = Arrangement.spacedBy(9.dp)) {
                                BLGlassButton(
                                    label = "ВЫБРАТЬ СБОРКУ",
                                    modifier = Modifier.weight(1f),
                                    compact = true,
                                    onClick = onPickInstance
                                )
                                if (instance != null && !legacyBuild) {
                                    BLGlassButton(
                                        label = "НАСТРОИТЬ",
                                        modifier = Modifier.weight(0.78f),
                                        compact = true,
                                        onClick = onEditInstance
                                    )
                                }
                            }
                        }
                    }

                    BLGlassButton(
                        label = when {
                            instance == null || legacyBuild -> "СОЗДАЙ НОВУЮ СБОРКУ"
                            isReady -> "ЗАПУСТИТЬ ИГРУ"
                            else -> "СКАЧАТЬ И УСТАНОВИТЬ"
                        },
                        modifier = Modifier.fillMaxWidth()
                            .onGloballyPositioned { guideController?.capture("play", it.boundsInRoot()) },
                        primary = true,
                        icon = Icons.Filled.PlayArrow,
                        enabled = instance != null && !legacyBuild,
                        height = 62.dp,
                        onClick = onPlay
                    )

                    BLGlassButton(
                        label = "СОЗДАТЬ НОВУЮ СБОРКУ",
                        modifier = Modifier.fillMaxWidth()
                            .onGloballyPositioned { guideController?.capture("create", it.boundsInRoot()) },
                        icon = Icons.Filled.Add,
                        height = 52.dp,
                        onClick = onCreateInstance
                    )

                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        BLQuickCard(
                            modifier = Modifier.weight(1f)
                                .onGloballyPositioned { guideController?.capture("mods", it.boundsInRoot()) },
                            title = "МОДЫ И ТЕКСТУРЫ",
                            subtitle = "Дополнения для игры",
                            icon = Icons.Outlined.Extension,
                            onClick = { onNavigate("mods") }
                        )
                        BLQuickCard(
                            modifier = Modifier.weight(1f)
                                .onGloballyPositioned { guideController?.capture("controls", it.boundsInRoot()) },
                            title = "УПРАВЛЕНИЕ",
                            subtitle = "Настройка сенсорных кнопок",
                            icon = Icons.Outlined.Tune,
                            onClick = { onNavigate("gui_editor") }
                        )
                    }

                    BLGlassPanel(Modifier.fillMaxWidth(), radius = 18.dp, intensity = 0.7f) {
                        Column(Modifier.padding(15.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            Text("СОСТОЯНИЕ ИГРЫ", color = BLGlassMuted, fontSize = 10.sp,
                                letterSpacing = 1.sp, fontWeight = FontWeight.Bold)
                            HomeInfoRow("Графический движок", renderer)
                            HomeInfoRow("Версия Minecraft", instance?.mcVersion ?: "Не выбрана")
                            HomeInfoRow("Готовность", when { legacyBuild -> "Старая сборка не поддерживается"; isReady -> "Можно запускать"; else -> "Нужна установка" })
                        }
                    }
                }
            }
        } else {
            Column(
                Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(14.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                BLGlassPanel(Modifier.fillMaxWidth(), radius = 20.dp) {
                    Row(
                        Modifier.padding(13.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(9.dp)
                    ) {
                        Image(painterResource(com.israadev.nuxlauncher.R.drawable.bl_client_icon),
                            "Значок BOUNTY CLIENT", Modifier.size(43.dp), contentScale = ContentScale.Fit)
                        Column(Modifier.weight(1f)) {
                            Text("BOUNTY CLIENT", color = BLGlassWhite, fontSize = 16.sp,
                                fontWeight = FontWeight.ExtraBold)
                            Text("КЛИЕНТ MINECRAFT JAVA", color = BLGlassMuted, fontSize = 9.sp)
                        }
                        HomeSoundAction(soundEnabled) {
                            soundEnabled = !soundEnabled
                            BLSoundEffects.setEnabled(context, soundEnabled)
                        }
                    }
                }
                Text("ТВОЯ ИГРА. ТВОИ ПРАВИЛА.", color = BLGlassWhite,
                    fontSize = 23.sp, fontWeight = FontWeight.ExtraBold)
                BLGlassPanel(
                    Modifier.fillMaxWidth().onGloballyPositioned { guideController?.capture("profile", it.boundsInRoot()) }
                ) {
                    Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Outlined.Person, "Профиль", tint = BLGlassWhite)
                        Spacer(Modifier.width(8.dp))
                        Column(Modifier.weight(1f)) {
                            Text(accountName, color = BLGlassWhite, fontWeight = FontWeight.Bold)
                            Text(accountDescription, color = BLGlassMuted, fontSize = 10.sp)
                        }
                        HomeHeaderAction("АККАУНТЫ") { onNavigate("accounts") }
                    }
                }
                BLGlassPanel(
                    Modifier.fillMaxWidth().onGloballyPositioned { guideController?.capture("version", it.boundsInRoot()) }
                ) {
                    Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        Text("ВЫБРАННАЯ СБОРКА", color = BLGlassMuted, fontSize = 10.sp, fontWeight = FontWeight.Bold)
                        Text(if (legacyBuild) "Старая сборка" else instance?.name ?: "Сборка не выбрана", color = BLGlassWhite,
                            fontSize = 18.sp, fontWeight = FontWeight.Bold)
                        Text(if (legacyBuild) "Эта сборка больше не поддерживается. Создай новую."
                            else instance?.let { "Minecraft " + it.mcVersion + " • " + loader }
                                ?: "Выбери готовую сборку или создай новую.",
                            color = BLGlassMuted, fontSize = 11.sp)
                        BLGlassButton("ВЫБРАТЬ СБОРКУ", modifier = Modifier.fillMaxWidth(),
                            compact = true, onClick = onPickInstance)
                        if (instance != null && !legacyBuild) BLGlassButton("НАСТРОИТЬ СБОРКУ", modifier = Modifier.fillMaxWidth(),
                            compact = true, onClick = onEditInstance)
                    }
                }
                BLGlassButton(
                    label = if (isReady) "ЗАПУСТИТЬ ИГРУ" else "СКАЧАТЬ И УСТАНОВИТЬ",
                    modifier = Modifier.fillMaxWidth().onGloballyPositioned {
                        guideController?.capture("play", it.boundsInRoot())
                    },
                    primary = true,
                    icon = Icons.Filled.PlayArrow,
                    enabled = instance != null && !legacyBuild,
                    height = 56.dp,
                    onClick = onPlay
                )
                BLGlassButton("СОЗДАТЬ НОВУЮ СБОРКУ", modifier = Modifier.fillMaxWidth()
                    .onGloballyPositioned { guideController?.capture("create", it.boundsInRoot()) },
                    icon = Icons.Filled.Add, onClick = onCreateInstance)
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    BLQuickCard(Modifier.weight(1f).onGloballyPositioned {
                        guideController?.capture("mods", it.boundsInRoot())
                    }, "МОДЫ И ТЕКСТУРЫ", "Дополнения для игры", Icons.Outlined.Extension) {
                        onNavigate("mods")
                    }
                    BLQuickCard(Modifier.weight(1f).onGloballyPositioned {
                        guideController?.capture("controls", it.boundsInRoot())
                    }, "УПРАВЛЕНИЕ", "Сенсорные кнопки", Icons.Outlined.Tune) {
                        onNavigate("gui_editor")
                    }
                }
                BLGlassPanel(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        Text("СОСТОЯНИЕ ИГРЫ", color = BLGlassMuted, fontSize = 10.sp,
                            fontWeight = FontWeight.Bold)
                        HomeInfoRow("Графический движок", renderer)
                        HomeInfoRow("Версия Minecraft", instance?.mcVersion ?: "Не выбрана")
                        HomeInfoRow("Готовность", when { legacyBuild -> "Старая сборка не поддерживается"; isReady -> "Можно запускать"; else -> "Нужна установка" })
                    }
                }
                Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                    HomeHeaderAction("ПОДСКАЗКА") { if (guideController != null) guideController.start() else onOpenHelp() }
                    HomeHeaderAction("О КЛИЕНТЕ", onOpenAbout)
                }
                Text(appVersion, color = BLGlassMuted, fontSize = 10.sp)
            }
        }
        guideController?.let { BLSpotlightGuideOverlay(it) }
    }
}

@Composable
private fun BLGlassPanel(
    modifier: Modifier = Modifier,
    radius: Dp = 19.dp,
    intensity: Float = 1f,
    content: @Composable BoxScope.() -> Unit
) {
    val shape = RoundedCornerShape(radius)
    Surface(
        modifier = modifier,
        shape = shape,
        color = Color.White.copy(alpha = 0.055f * intensity),
        contentColor = BLGlassWhite,
        border = androidx.compose.foundation.BorderStroke(
            1.dp,
            Brush.linearGradient(
                listOf(
                    Color.White.copy(alpha = 0.38f * intensity),
                    Color.White.copy(alpha = 0.10f * intensity),
                    Color.White.copy(alpha = 0.23f * intensity)
                )
            )
        ),
        shadowElevation = 9.dp,
        tonalElevation = 0.dp
    ) {
        Box(
            Modifier.fillMaxWidth().background(
                Brush.verticalGradient(
                    listOf(
                        Color.White.copy(alpha = 0.085f * intensity),
                        Color.White.copy(alpha = 0.025f * intensity),
                        Color.White.copy(alpha = 0.055f * intensity)
                    )
                )
            )
        ) {
            Box(
                Modifier.fillMaxWidth().height(1.dp).align(Alignment.TopCenter)
                    .background(Color.White.copy(alpha = 0.28f * intensity))
            )
            content()
        }
    }
}

@Composable
private fun BLGlassButton(
    label: String,
    modifier: Modifier = Modifier,
    primary: Boolean = false,
    icon: ImageVector? = null,
    compact: Boolean = false,
    enabled: Boolean = true,
    height: Dp = if (compact) 42.dp else 50.dp,
    onClick: () -> Unit
) {
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val scale by animateFloatAsState(
        targetValue = if (pressed) 0.975f else 1f,
        animationSpec = tween(150, easing = FastOutSlowInEasing),
        label = "bl-glass-button-scale"
    )
    val shape = RoundedCornerShape(if (compact) 13.dp else 16.dp)
    val foreground = if (primary) Color.Black else Color.White
    Surface(
        modifier = modifier.graphicsLayer { scaleX = scale; scaleY = scale }
            .clip(shape)
            .clickable(
                interactionSource = interaction,
                indication = null,
                enabled = enabled,
                onClick = onClick
            ),
        shape = shape,
        color = if (primary) Color.White else Color.White.copy(alpha = if (enabled) 0.065f else 0.025f),
        contentColor = foreground,
        border = if (primary) {
            androidx.compose.foundation.BorderStroke(1.dp, Color.White)
        } else {
            androidx.compose.foundation.BorderStroke(
                1.dp,
                Brush.linearGradient(listOf(Color.White.copy(alpha = 0.32f), Color.White.copy(alpha = 0.10f)))
            )
        },
        shadowElevation = if (primary) 8.dp else 1.dp
    ) {
        Row(
            Modifier.fillMaxWidth().heightIn(min = height).padding(horizontal = if (compact) 11.dp else 16.dp,
                vertical = if (compact) 8.dp else 12.dp),
            horizontalArrangement = Arrangement.Center,
            verticalAlignment = Alignment.CenterVertically
        ) {
            if (icon != null) {
                Icon(icon, null, tint = foreground, modifier = Modifier.size(if (compact) 17.dp else 22.dp))
                Spacer(Modifier.width(8.dp))
            }
            Text(
                label,
                color = foreground,
                fontSize = if (compact) 10.sp else 12.sp,
                fontWeight = FontWeight.ExtraBold,
                letterSpacing = 0.35.sp,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )
        }
    }
}

@Composable
private fun HomeSoundAction(enabled: Boolean, onClick: () -> Unit) {
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val scale by animateFloatAsState(if (pressed) 0.94f else 1f, tween(140), label = "bl-sound-scale")
    Surface(
        modifier = Modifier.size(42.dp).graphicsLayer { scaleX = scale; scaleY = scale }
            .clickable(interactionSource = interaction, indication = null, onClick = onClick),
        color = Color.White.copy(alpha = 0.07f),
        shape = RoundedCornerShape(14.dp),
        border = androidx.compose.foundation.BorderStroke(1.dp, BLGlassLine)
    ) {
        Box(contentAlignment = Alignment.Center) {
            Icon(
                imageVector = if (enabled) Icons.Outlined.VolumeUp else Icons.Outlined.VolumeOff,
                contentDescription = if (enabled) "Выключить звуки интерфейса" else "Включить звуки интерфейса",
                tint = Color.White,
                modifier = Modifier.size(19.dp)
            )
        }
    }
}

@Composable
private fun HomeHeaderAction(label: String, onClick: () -> Unit) {
    BLGlassButton(label = label, compact = true, height = 39.dp, onClick = onClick)
}

@Composable
private fun HomeInfoRow(label: String, value: String) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text(label, color = BLGlassMuted, fontSize = 11.sp, modifier = Modifier.weight(1f))
        Text(value, color = Color.White, fontSize = 11.sp, fontWeight = FontWeight.SemiBold,
            maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

@Composable
private fun BLQuickCard(
    modifier: Modifier,
    title: String,
    subtitle: String,
    icon: ImageVector,
    onClick: () -> Unit
) {
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val scale by animateFloatAsState(if (pressed) 0.975f else 1f, tween(150), label = "bl-quick-card")
    val shape = RoundedCornerShape(18.dp)
    Surface(
        modifier = modifier.heightIn(min = 112.dp).graphicsLayer { scaleX = scale; scaleY = scale }
            .clip(shape).clickable(interactionSource = interaction, indication = null, onClick = onClick),
        shape = shape,
        color = Color.White.copy(alpha = 0.055f),
        border = androidx.compose.foundation.BorderStroke(
            1.dp, Brush.linearGradient(listOf(Color.White.copy(alpha = 0.34f), Color.White.copy(alpha = 0.10f)))
        ),
        shadowElevation = 5.dp
    ) {
        Box(Modifier.background(Brush.verticalGradient(
            listOf(Color.White.copy(alpha = 0.085f), Color.White.copy(alpha = 0.025f))
        )).padding(13.dp)) {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Icon(icon, null, tint = Color.White, modifier = Modifier.size(22.dp))
                Text(title, color = Color.White, fontWeight = FontWeight.Bold, fontSize = 11.sp,
                    lineHeight = 14.sp, maxLines = 2, overflow = TextOverflow.Ellipsis)
                Text(subtitle, color = BLGlassMuted, fontSize = 10.sp,
                    lineHeight = 14.sp, maxLines = 2, overflow = TextOverflow.Ellipsis)
            }
        }
    }
}
