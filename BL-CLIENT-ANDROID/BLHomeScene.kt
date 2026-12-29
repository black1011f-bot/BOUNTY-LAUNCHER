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
        val homeScrollState = rememberScrollState()
        val compactLayout = maxWidth < 600.dp
        val contentSidePadding = if (compactLayout) 15.dp else 24.dp
        val versionListMaxHeight = (maxHeight * 0.28f).coerceIn(112.dp, 208.dp)
        val topBrandAlpha by animateFloatAsState(
            targetValue = if (homeScrollState.value > 24) 0.72f else 1f,
            animationSpec = tween(220),
            label = "bounty-home-brand-scroll"
        )

        // Один фон на экран: пользовательский зимний кадр уже установлен общим слоем DashboardScreen.
        // Не добавляем вторую фотографию поверх него — стеклянные панели показывают фон сквозь себя.
        Box(
            Modifier.fillMaxSize().background(
                Brush.verticalGradient(
                    0f to Color(0x16070D16),
                    0.48f to Color(0x08070D16),
                    1f to Color(0x44050A12)
                )
            )
        )

        // Маленькая закреплённая панель навигации. Большой заголовок находится в прокручиваемом содержимом.
        Row(
            modifier = Modifier
                .align(Alignment.TopCenter)
                .fillMaxWidth()
                .padding(horizontal = contentSidePadding, vertical = 9.dp)
                .zIndex(12f),
            horizontalArrangement = Arrangement.spacedBy(9.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column(
                modifier = Modifier.weight(1f).graphicsLayer(alpha = topBrandAlpha),
                verticalArrangement = Arrangement.spacedBy(0.dp)
            ) {
                Text(
                    text = "BOUNTY",
                    color = Color.White,
                    fontSize = 17.sp,
                    lineHeight = 18.sp,
                    fontWeight = FontWeight.Black,
                    letterSpacing = 1.1.sp
                )
                Text(
                    text = "CLIENT  /  MINECRAFT JAVA",
                    color = Color.White.copy(alpha = 0.72f),
                    fontSize = 8.sp,
                    fontWeight = FontWeight.Bold,
                    letterSpacing = 1.05.sp
                )
            }
            BLNavigationMenu(
                currentTab = "home",
                modifier = Modifier.onGloballyPositioned { guideController?.capture("menu", it.boundsInRoot()) },
                onNavigate = onNavigate,
                onOpenAbout = onOpenAbout
            )
            val profileShape = RoundedCornerShape(14.dp)
            Surface(
                modifier = Modifier
                    .size(43.dp)
                    .clip(profileShape)
                    .clickable(
                        interactionSource = remember { MutableInteractionSource() },
                        indication = null
                    ) { onNavigate("accounts") }
                    .blLiquidGlass(profileShape, selected = false)
                    .onGloballyPositioned { guideController?.capture("profile", it.boundsInRoot()) },
                shape = profileShape,
                color = Color.Transparent,
                border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.36f)),
                shadowElevation = 9.dp
            ) {
                Box(
                    modifier = Modifier.fillMaxSize().background(Color.White.copy(alpha = 0.035f)),
                    contentAlignment = Alignment.Center
                ) {
                    if (profileHead != null) {
                        Image(
                            bitmap = profileHead!!,
                            contentDescription = "Аватар аккаунта",
                            contentScale = ContentScale.FillBounds,
                            modifier = Modifier.fillMaxSize().padding(4.dp).clip(RoundedCornerShape(10.dp))
                        )
                    } else {
                        androidx.compose.material3.Icon(
                            imageVector = Icons.Outlined.Person,
                            contentDescription = "Аккаунт",
                            tint = Color.White,
                            modifier = Modifier.size(22.dp)
                        )
                    }
                }
            }
        }

        Column(
            modifier = Modifier
                .align(Alignment.TopCenter)
                .fillMaxSize()
                .padding(top = 66.dp, bottom = 10.dp)
                .widthIn(max = 720.dp)
                .verticalScroll(homeScrollState)
                .padding(horizontal = contentSidePadding, vertical = 9.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            val heroShape = RoundedCornerShape(24.dp)
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .blLiquidGlass(heroShape, selected = true)
                    .padding(horizontal = 17.dp, vertical = 16.dp)
                    .onGloballyPositioned { guideController?.capture("home_hero", it.boundsInRoot()) },
                verticalArrangement = Arrangement.spacedBy(6.dp)
            ) {
                Text(
                    text = "ТВОЙ ИГРОВОЙ ЦЕНТР",
                    color = Color.White.copy(alpha = 0.74f),
                    fontSize = 9.sp,
                    fontWeight = FontWeight.Bold,
                    letterSpacing = 1.65.sp
                )
                Text(
                    text = "BOUNTY CLIENT",
                    color = Color.White,
                    fontSize = if (compactLayout) 25.sp else 30.sp,
                    lineHeight = if (compactLayout) 29.sp else 34.sp,
                    fontWeight = FontWeight.Black,
                    letterSpacing = 0.3.sp
                )
                Text(
                    text = "Выбери сборку, настрой клиент и запускай Minecraft Java Edition.",
                    color = Color.White.copy(alpha = 0.82f),
                    fontSize = 12.sp,
                    lineHeight = 17.sp,
                    fontWeight = FontWeight.Medium
                )
                if (instance != null) {
                    Spacer(Modifier.height(2.dp))
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .clip(RoundedCornerShape(12.dp))
                            .background(Color.White.copy(alpha = 0.075f))
                            .padding(horizontal = 11.dp, vertical = 8.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                            Text(
                                text = "ВЫБРАННАЯ СБОРКА",
                                color = Color.White.copy(alpha = 0.64f),
                                fontSize = 8.sp,
                                fontWeight = FontWeight.Bold,
                                letterSpacing = 1.sp
                            )
                            Text(
                                text = instance.name,
                                color = Color.White,
                                fontSize = 12.sp,
                                fontWeight = FontWeight.Bold,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                            Text(
                                text = "Minecraft " + instance.mcVersion + " • " + instance.loader.uppercase(),
                                color = Color.White.copy(alpha = 0.72f),
                                fontSize = 9.sp,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                        }
                        Text(
                            text = if (isReady) "ГОТОВО" else "НЕ ГОТОВО",
                            color = Color.White.copy(alpha = 0.92f),
                            fontSize = 8.sp,
                            fontWeight = FontWeight.ExtraBold,
                            letterSpacing = 0.6.sp
                        )
                    }
                }
            }

            val versionsShape = RoundedCornerShape(22.dp)
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .blLiquidGlass(versionsShape, selected = false)
                    .padding(13.dp)
                    .onGloballyPositioned { guideController?.capture("version", it.boundsInRoot()) },
                verticalArrangement = Arrangement.spacedBy(9.dp)
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                        Text(
                            text = "МОИ СБОРКИ",
                            color = Color.White,
                            fontSize = 12.sp,
                            fontWeight = FontWeight.ExtraBold,
                            letterSpacing = 1.05.sp
                        )
                        Text(
                            text = "Установленные версии Minecraft",
                            color = Color.White.copy(alpha = 0.70f),
                            fontSize = 10.sp,
                            fontWeight = FontWeight.Medium
                        )
                    }
                    HomeGlassButton(
                        label = "ВСЕ",
                        modifier = Modifier.widthIn(min = 60.dp, max = 76.dp),
                        compact = true,
                        onClick = onPickInstance
                    )
                }

                if (installedVersions.isEmpty()) {
                    Box(
                        modifier = Modifier
                            .fillMaxWidth()
                            .heightIn(min = 76.dp)
                            .clip(RoundedCornerShape(14.dp))
                            .background(Color.White.copy(alpha = 0.045f)),
                        contentAlignment = Alignment.Center
                    ) {
                        Text(
                            text = "Здесь появятся твои установленные сборки",
                            color = Color.White.copy(alpha = 0.78f),
                            fontSize = 11.sp,
                            textAlign = TextAlign.Center,
                            lineHeight = 16.sp,
                            modifier = Modifier.padding(horizontal = 12.dp)
                        )
                    }
                } else {
                    LazyColumn(
                        modifier = Modifier
                            .fillMaxWidth()
                            .heightIn(max = versionListMaxHeight),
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

                HomeGlassButton(
                    label = "Добавить версию",
                    modifier = Modifier.fillMaxWidth(),
                    compact = true,
                    onClick = onCreateInstance
                )
            }

            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .onGloballyPositioned { guideController?.capture("play", it.boundsInRoot()) },
                horizontalArrangement = Arrangement.spacedBy(9.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                HomeGlassButton(
                    label = "ИГРАТЬ",
                    modifier = Modifier.weight(1f),
                    primary = true,
                    enabled = instance != null && !legacyBuild,
                    onClick = onPlay
                )
                HomeGlassButton(
                    label = "МОДЫ И ТЕКСТУРПАКИ",
                    modifier = Modifier
                        .weight(1.2f)
                        .onGloballyPositioned { guideController?.capture("mods", it.boundsInRoot()) },
                    compact = true,
                    onClick = { onNavigate("mods") }
                )
            }

            Text(
                text = "BOUNTY CLIENT  •  ARM64",
                color = Color.White.copy(alpha = 0.56f),
                fontSize = 8.sp,
                fontWeight = FontWeight.SemiBold,
                letterSpacing = 1.2.sp,
                modifier = Modifier.fillMaxWidth().padding(top = 1.dp, bottom = 6.dp),
                textAlign = TextAlign.Center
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
