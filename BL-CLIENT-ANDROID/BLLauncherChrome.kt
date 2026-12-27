package com.israadev.nuxlauncher.ui.screens

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.animation.scaleOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.animation.slideOutVertically
import androidx.compose.animation.togetherWith
import androidx.compose.animation.core.tween
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.interaction.collectIsHoveredAsState
import androidx.compose.foundation.hoverable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.*
import androidx.compose.material3.Icon
import androidx.compose.material3.Surface
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay

private val BLNavBlack = Color(0xA64A6078)
private val BLNavSurface = Color(0x6B6A88A8)
private val BLNavLine = Color(0x66D5E4F4)
private val BLNavWhite = Color(0xFFF4F6F8)
private val BLNavMuted = Color(0xFF9AA4B0)

/**
 * Legacy rail deliberately disabled: all launcher sections are opened from BLNavigationMenu.
 * Keep the no-op API so older generated dashboard code remains source-compatible.
 */
fun blLauncherSidebarWidth(screenWidthDp: Int): androidx.compose.ui.unit.Dp = 0.dp

@Composable
fun BLLauncherSidebar(
    currentTab: String,
    width: androidx.compose.ui.unit.Dp,
    modifier: Modifier = Modifier,
    onNavigate: (String) -> Unit
) {
    // Intentionally empty. The old left-side navigation panel is removed.
}

private data class BLQuickNavItem(
    val label: String,
    val route: String
)

private val BLQuickNavItems = listOf(
    BLQuickNavItem("Главная", "home"),
    BLQuickNavItem("Версии", "versions"),
    BLQuickNavItem("Управление", "gui_editor"),
    BLQuickNavItem("Растяг", "stretch"),
    BLQuickNavItem("FPS", "fps"),
    BLQuickNavItem("BL-Features", "features"),
    BLQuickNavItem("Моды и текстурпаки", "mods"),
    BLQuickNavItem("Аккаунты", "accounts"),
    BLQuickNavItem("Прицел", "crosshair"),
    BLQuickNavItem("Настройки", "settings"),
    BLQuickNavItem("О клиенте", "about")
)

/** Compact animated hamburger menu shared by every launcher section. */
@Composable
fun BLNavigationMenu(
    currentTab: String,
    modifier: Modifier = Modifier,
    onNavigate: (String) -> Unit,
    onOpenAbout: (() -> Unit)? = null
) {
    var expanded by rememberSaveable { mutableStateOf(false) }
    val menuInteraction = remember { MutableInteractionSource() }
    val menuPressed by menuInteraction.collectIsPressedAsState()
    val menuHovered by menuInteraction.collectIsHoveredAsState()
    val menuScale by animateFloatAsState(
        targetValue = if (menuPressed) 0.94f else if (menuHovered) 1.035f else 1f,
        animationSpec = tween(135),
        label = "bl-menu-button-scale"
    )
    val selectedRoute = when (currentTab) {
        "create_instance" -> "versions"
        "instance_content", "mods" -> "mods"
        "graphics" -> "fps"
        else -> currentTab
    }

    BoxWithConstraints(modifier = modifier) {
        val menuMaxHeight = (maxHeight * 0.78f).coerceAtLeast(190.dp)
        Column(
            horizontalAlignment = Alignment.End,
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            Surface(
                modifier = Modifier
                    .size(43.dp)
                    .scale(menuScale)
                    .clip(RoundedCornerShape(13.dp))
                    .hoverable(menuInteraction)
                    .clickable(
                        interactionSource = menuInteraction,
                        indication = null
                    ) { expanded = !expanded },
                shape = RoundedCornerShape(13.dp),
                color = BLNavBlack,
                border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.56f)),
                shadowElevation = 9.dp
            ) {
                Box(
                    Modifier.fillMaxSize().background(Color.White.copy(alpha = 0.055f)),
                    contentAlignment = Alignment.Center
                ) {
                    androidx.compose.animation.AnimatedContent(
                        targetState = expanded,
                        transitionSpec = {
                            fadeIn(tween(130)) togetherWith fadeOut(tween(90))
                        },
                        label = "bl-menu-icon"
                    ) { open ->
                        Icon(
                            imageVector = if (open) Icons.Outlined.Close else Icons.Outlined.Menu,
                            contentDescription = if (open) "Закрыть меню" else "Открыть меню",
                            tint = Color.White,
                            modifier = Modifier.size(21.dp)
                        )
                    }
                }
            }

            AnimatedVisibility(
                visible = expanded,
                enter = fadeIn(tween(170)) +
                    scaleIn(tween(210), initialScale = 0.94f) +
                    slideInVertically(tween(210)) { -it / 16 },
                exit = fadeOut(tween(120)) +
                    scaleOut(tween(140), targetScale = 0.97f) +
                    slideOutVertically(tween(140)) { -it / 20 }
            ) {
                Surface(
                    modifier = Modifier
                        .width(238.dp)
                        .heightIn(max = menuMaxHeight),
                    shape = RoundedCornerShape(18.dp),
                    color = BLNavBlack,
                    border = androidx.compose.foundation.BorderStroke(
                        1.dp,
                        androidx.compose.ui.graphics.Brush.linearGradient(
                            listOf(Color.White.copy(alpha = 0.48f), Color.White.copy(alpha = 0.12f), Color.White.copy(alpha = 0.30f))
                        )
                    ),
                    shadowElevation = 16.dp
                ) {
                    Column(
                        Modifier.fillMaxWidth()
                            .verticalScroll(rememberScrollState())
                            .padding(8.dp),
                        verticalArrangement = Arrangement.spacedBy(5.dp)
                    ) {
                        Row(
                            Modifier.fillMaxWidth().padding(horizontal = 8.dp, vertical = 6.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(10.dp)
                        ) {
                            Image(
                                painter = painterResource(com.israadev.nuxlauncher.R.drawable.bl_client_icon),
                                contentDescription = "BOUNTY LAUNCHER",
                                contentScale = ContentScale.Fit,
                                modifier = Modifier.size(36.dp).clip(RoundedCornerShape(9.dp))
                            )
                            Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                                Text(
                                    "BL-CLIENT",
                                    color = BLNavWhite,
                                    fontSize = 12.sp,
                                    fontWeight = FontWeight.Black,
                                    letterSpacing = 0.8.sp
                                )
                                Text(
                                    "РАЗДЕЛЫ КЛИЕНТА",
                                    color = BLNavMuted,
                                    fontSize = 8.sp,
                                    fontWeight = FontWeight.Bold,
                                    letterSpacing = 1.0.sp
                                )
                            }
                        }
                        Box(Modifier.fillMaxWidth().height(1.dp).background(BLNavLine))
                        val visibleItems = BLQuickNavItems.filter { currentTab != "home" || it.route != "home" }
                        visibleItems.forEachIndexed { index, item ->
                            BLQuickNavRow(
                                item = item,
                                selected = selectedRoute == item.route,
                                delayMillis = index * 24,
                                onClick = {
                                    expanded = false
                                    if (item.route == "about" && onOpenAbout != null) onOpenAbout()
                                    else onNavigate(item.route)
                                }
                            )
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun BLQuickNavRow(
    item: BLQuickNavItem,
    selected: Boolean,
    delayMillis: Int,
    onClick: () -> Unit
) {
    var visible by remember { mutableStateOf(false) }
    val rowInteraction = remember { MutableInteractionSource() }
    val rowPressed by rowInteraction.collectIsPressedAsState()
    val rowHovered by rowInteraction.collectIsHoveredAsState()
    val rowScale by animateFloatAsState(
        targetValue = if (rowPressed) 0.965f else if (rowHovered) 1.015f else 1f,
        animationSpec = tween(120),
        label = "bl-menu-row-scale"
    )
    LaunchedEffect(item.route) {
        delay(delayMillis.toLong())
        visible = true
    }

    AnimatedVisibility(
        visible = visible,
        enter = fadeIn(tween(180)) +
            slideInHorizontally(tween(210)) { it / 7 } +
            scaleIn(tween(190), initialScale = 0.97f),
        exit = fadeOut(tween(90)) + slideOutHorizontally(tween(110)) { it / 10 }
    ) {
        val shape = RoundedCornerShape(11.dp)
        Surface(
            modifier = Modifier
                .fillMaxWidth()
                .scale(rowScale)
                .clip(shape)
                .hoverable(rowInteraction)
                .clickable(interactionSource = rowInteraction, indication = null, onClick = onClick),
            shape = shape,
            color = if (selected) BLNavSurface else Color.Transparent,
            border = androidx.compose.foundation.BorderStroke(
                if (selected) 1.dp else 0.dp,
                if (selected) Color.White.copy(alpha = 0.34f) else Color.Transparent
            )
        ) {
            Row(
                Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 11.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    item.label,
                    color = if (selected) Color.White else Color(0xFFE0E4E9),
                    fontSize = 12.sp,
                    letterSpacing = 0.1.sp,
                    fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.weight(1f)
                )
                if (selected) {
                    Box(
                        Modifier.size(5.dp).clip(RoundedCornerShape(50)).background(Color.White)
                    )
                }
            }
        }
    }
}
