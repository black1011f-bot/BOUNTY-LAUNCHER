package com.israadev.nuxlauncher.ui.screens

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.animation.core.tween
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.interaction.collectIsHoveredAsState
import androidx.compose.foundation.hoverable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Person
import androidx.compose.material3.Surface
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.layout.boundsInRoot
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.zIndex
import com.israadev.nuxlauncher.core.models.Instance
import com.israadev.nuxlauncher.core.models.UserAccount
import com.israadev.nuxlauncher.core.skin.SkinUtils

@Composable
fun BLHomeScene(
    instance: Instance?,
    instances: List<Instance>,
    selectedInstanceId: String?,
    onSelectInstance: (Instance) -> Unit,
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
    val compatibility = listOf(showSkin, skinScale, rendererLabel, isReady, onOpenHelp, onEditInstance, startInset, endInset)
    val context = LocalContext.current
    val guideController = LocalBLGuideController.current
    val legacyBuild = instance?.loader?.let {
        it.contains("rust", true) || it.contains("starling", true) || it.contains("horizon", true)
    } ?: false
    val installedVersions = remember(instances) {
        instances.filter { it.isDownloaded }.sortedByDescending { it.createdTime }
    }

    var profileHead by remember(account?.id, account?.customSkinPath, account?.skinUrl) {
        mutableStateOf<ImageBitmap?>(null)
    }

    LaunchedEffect(account?.id, account?.customSkinPath, account?.skinUrl) {
        profileHead = if (account == null) null else {
            runCatching { SkinUtils.getAccountHeadBitmap(context, account, 96).asImageBitmap() }.getOrNull()
        }
    }

    BoxWithConstraints(modifier.fillMaxSize()) {
        // Общий анимированный фон рисуется DashboardScreen под всеми разделами.
        // Здесь не создаём непрозрачный слой и не перекрываем видео отдельной картинкой.
        Box(
            Modifier.fillMaxSize().background(
                Brush.verticalGradient(
                    0f to Color(0x120A1320),
                    0.55f to Color.Transparent,
                    1f to Color(0x1C0A1320)
                )
            )
        )

        // Название и библиотека установленных версий находятся справа.
        Column(
            modifier = Modifier
                .align(Alignment.TopEnd)
                .padding(top = 70.dp, end = 20.dp)
                .fillMaxWidth(0.52f)
                .widthIn(max = 455.dp),
            horizontalAlignment = Alignment.End,
            verticalArrangement = Arrangement.spacedBy(9.dp)
        ) {
            Text(
                text = "BOUNTY LAUNCHER",
                color = Color.White,
                fontSize = 31.sp,
                lineHeight = 35.sp,
                fontWeight = FontWeight.Black,
                letterSpacing = 0.2.sp,
                textAlign = TextAlign.End,
                modifier = Modifier.fillMaxWidth()
            )

            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .blLiquidGlass(RoundedCornerShape(19.dp), selected = true)
                    .padding(12.dp)
                    .onGloballyPositioned { guideController?.capture("version", it.boundsInRoot()) },
                verticalArrangement = Arrangement.spacedBy(9.dp)
            ) {
                Text(
                    text = "УСТАНОВЛЕННЫЕ ВЕРСИИ",
                    color = Color.White.copy(alpha = 0.82f),
                    fontSize = 10.sp,
                    fontWeight = FontWeight.Bold,
                    letterSpacing = 1.05.sp
                )

                if (installedVersions.isEmpty()) {
                    Box(
                        modifier = Modifier.fillMaxWidth().heightIn(min = 76.dp),
                        contentAlignment = Alignment.Center
                    ) {
                        Text(
                            text = "Пока нет загруженных версий Minecraft",
                            color = Color.White.copy(alpha = 0.88f),
                            fontSize = 12.sp,
                            textAlign = TextAlign.Center,
                            lineHeight = 17.sp
                        )
                    }
                } else {
                    LazyColumn(
                        modifier = Modifier
                            .fillMaxWidth()
                            .heightIn(min = 84.dp, max = (maxHeight * 0.34f).coerceIn(110.dp, 174.dp)),
                        verticalArrangement = Arrangement.spacedBy(6.dp)
                    ) {
                        items(installedVersions, key = { it.id }) { installed ->
                            HomeInstalledVersionRow(
                                instance = installed,
                                selected = installed.id == selectedInstanceId,
                                onClick = { onSelectInstance(installed) }
                            )
                        }
                    }
                }
            }

            HomeGlassButton(
                label = "Добавить версию",
                modifier = Modifier.widthIn(min = 170.dp, max = 218.dp),
                compact = true,
                onClick = onCreateInstance
            )
        }

        // Главное меню и миниатюра профиля — две отдельные компактные кнопки.
        Row(
            modifier = Modifier.align(Alignment.TopEnd).padding(top = 14.dp, end = 18.dp).zIndex(12f),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            BLNavigationMenu(
                currentTab = "home",
                modifier = Modifier.onGloballyPositioned { guideController?.capture("menu", it.boundsInRoot()) },
                onNavigate = onNavigate,
                onOpenAbout = onOpenAbout
            )
            Surface(
                modifier = Modifier
                    .size(43.dp)
                    .clip(RoundedCornerShape(12.dp))
                    .clickable(
                        interactionSource = remember { MutableInteractionSource() },
                        indication = null
                    ) { onNavigate("accounts") }
                    .onGloballyPositioned { guideController?.capture("profile", it.boundsInRoot()) },
                shape = RoundedCornerShape(12.dp),
                color = Color(0x754F647D),
                border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.54f)),
                shadowElevation = 7.dp
            ) {
                Box(
                    modifier = Modifier.fillMaxSize().background(Color.White.copy(alpha = 0.08f)),
                    contentAlignment = Alignment.Center
                ) {
                    if (profileHead != null) {
                        Image(
                            bitmap = profileHead!!,
                            contentDescription = "Голова скина профиля",
                            contentScale = ContentScale.FillBounds,
                            modifier = Modifier.fillMaxSize().padding(4.dp).clip(RoundedCornerShape(7.dp))
                        )
                    } else {
                        androidx.compose.material3.Icon(
                            imageVector = Icons.Outlined.Person,
                            contentDescription = "Аккаунт",
                            tint = Color.White,
                            modifier = Modifier.size(23.dp)
                        )
                    }
                }
            }
        }

        // Две основные кнопки стоят в нижней левой части поверх фона.
        Row(
            modifier = Modifier
                .align(Alignment.BottomStart)
                .fillMaxWidth(0.54f)
                .padding(start = 20.dp, bottom = 19.dp)
                .onGloballyPositioned { guideController?.capture("play", it.boundsInRoot()) },
            horizontalArrangement = Arrangement.spacedBy(10.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            HomeGlassButton(
                label = "Играть",
                modifier = Modifier.weight(0.86f),
                primary = true,
                enabled = instance != null && !legacyBuild,
                onClick = onPlay
            )
            HomeGlassButton(
                label = "Моды и текстурпаки",
                modifier = Modifier.weight(1.35f)
                    .onGloballyPositioned { guideController?.capture("mods", it.boundsInRoot()) },
                onClick = { onNavigate("mods") }
            )
        }

        guideController?.let { BLSpotlightGuideOverlay(it) }
    }
}

@Composable
private fun HomeInstalledVersionRow(
    instance: Instance,
    selected: Boolean,
    onClick: () -> Unit
) {
    val shape = RoundedCornerShape(11.dp)
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val hovered by interaction.collectIsHoveredAsState()
    val rowScale by animateFloatAsState(
        targetValue = if (pressed) 0.97f else if (hovered) 1.012f else 1f,
        animationSpec = tween(120),
        label = "bl-home-version-press"
    )
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clip(shape)
            .background(if (selected) Color.White.copy(alpha = 0.22f) else Color(0x66475F78))
            .scale(rowScale)
            .hoverable(interaction)
            .clickable(interactionSource = interaction, indication = null, onClick = onClick)
            .padding(horizontal = 10.dp, vertical = 9.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(9.dp)
    ) {
        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(
                text = instance.name,
                color = Color.White,
                fontSize = 12.sp,
                fontWeight = if (selected) FontWeight.Bold else FontWeight.SemiBold,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )
            Text(
                text = "Minecraft ${instance.mcVersion} • ${instance.loader.uppercase()}",
                color = Color.White.copy(alpha = 0.74f),
                fontSize = 10.sp,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )
        }
        if (selected) {
            Text("✓", color = Color.White, fontSize = 16.sp, fontWeight = FontWeight.Bold)
        }
    }
}

@Composable
private fun HomeGlassButton(
    label: String,
    modifier: Modifier = Modifier,
    primary: Boolean = false,
    compact: Boolean = false,
    enabled: Boolean = true,
    onClick: () -> Unit
) {
    val shape = RoundedCornerShape(if (compact) 13.dp else 16.dp)
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val hovered by interaction.collectIsHoveredAsState()
    val buttonScale by animateFloatAsState(
        targetValue = if (pressed) 0.95f else if (hovered) 1.025f else 1f,
        animationSpec = tween(130),
        label = "bl-home-button-press"
    )
    Surface(
        modifier = modifier
            .scale(buttonScale)
            .clip(shape)
            .hoverable(interaction)
            .clickable(interactionSource = interaction, indication = null, enabled = enabled, onClick = onClick),
        shape = shape,
        color = if (primary) Color(0x885B7897) else Color(0x66485E77).copy(alpha = if (enabled) 1f else 0.55f),
        border = androidx.compose.foundation.BorderStroke(
            1.dp,
            if (primary) Color.White.copy(alpha = 0.78f) else Color.White.copy(alpha = if (enabled) 0.62f else 0.24f)
        ),
        shadowElevation = if (primary) 12.dp else 7.dp
    ) {
        Box(
            modifier = Modifier
                .background(
                    Brush.verticalGradient(
                        listOf(Color.White.copy(alpha = if (primary) 0.28f else 0.17f), Color.White.copy(alpha = 0.055f))
                    )
                )
                .heightIn(min = if (compact) 39.dp else 53.dp)
                .padding(horizontal = if (compact) 13.dp else 15.dp, vertical = if (compact) 8.dp else 12.dp),
            contentAlignment = Alignment.Center
        ) {
            Text(
                text = label,
                color = Color.White.copy(alpha = if (enabled) 1f else 0.55f),
                fontSize = if (compact) 11.sp else 13.sp,
                fontWeight = FontWeight.ExtraBold,
                letterSpacing = 0.15.sp,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )
        }
    }
}

@Composable
private fun HomeHamburgerButton(onClick: () -> Unit) {
    val shape = RoundedCornerShape(12.dp)
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val hovered by interaction.collectIsHoveredAsState()
    val buttonScale by animateFloatAsState(
        targetValue = if (pressed) 0.94f else if (hovered) 1.035f else 1f,
        animationSpec = tween(130),
        label = "bl-home-menu-press"
    )
    Surface(
        modifier = Modifier.size(43.dp).scale(buttonScale).clip(shape).hoverable(interaction).clickable(
            interactionSource = interaction,
            indication = null,
            onClick = onClick
        ),
        shape = shape,
        color = Color(0x754F647D),
        border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.54f)),
        shadowElevation = 7.dp
    ) {
        Column(
            modifier = Modifier.fillMaxSize(),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center
        ) {
            repeat(3) {
                Box(
                    Modifier.padding(vertical = 2.2.dp).width(18.dp).height(2.dp)
                        .clip(RoundedCornerShape(2.dp)).background(Color.White)
                )
            }
        }
    }
}

@Composable
private fun HomeMenuRow(label: String, onClick: () -> Unit) {
    val shape = RoundedCornerShape(10.dp)
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val hovered by interaction.collectIsHoveredAsState()
    val rowScale by animateFloatAsState(
        targetValue = if (pressed) 0.97f else if (hovered) 1.012f else 1f,
        animationSpec = tween(120),
        label = "bl-home-menu-row"
    )
    Row(
        modifier = Modifier.fillMaxWidth().scale(rowScale).clip(shape).hoverable(interaction)
            .clickable(interactionSource = interaction, indication = null, onClick = onClick)
            .padding(horizontal = 12.dp, vertical = 10.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Text(label, color = Color.White, fontSize = 12.sp, fontWeight = FontWeight.SemiBold,
            maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.weight(1f))
        Text("›", color = Color.White.copy(alpha = 0.72f), fontSize = 20.sp)
    }
}
