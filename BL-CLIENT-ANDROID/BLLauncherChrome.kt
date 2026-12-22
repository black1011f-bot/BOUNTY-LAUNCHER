package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Extension
import androidx.compose.material.icons.outlined.Home
import androidx.compose.material.icons.outlined.Person
import androidx.compose.material.icons.outlined.Settings
import androidx.compose.material.icons.outlined.ViewList
import androidx.compose.material3.Icon
import androidx.compose.material3.Surface
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private val BLNavBlack = Color(0xFF08090B)
private val BLNavSurface = Color(0xFF111318)
private val BLNavLine = Color(0xFF2C3037)
private val BLNavWhite = Color(0xFFF4F5F7)
private val BLNavMuted = Color(0xFF858B95)

/** Mobile layout: content uses the full portrait width; navigation is anchored to the bottom. */
fun blLauncherSidebarWidth(screenWidthDp: Int): Dp = 0.dp

@Composable
fun BLLauncherSidebar(
    currentTab: String,
    width: Dp,
    modifier: Modifier = Modifier,
    onNavigate: (String) -> Unit
) {
    val items = listOf(
        MobileNavItem("Главная", "home", Icons.Outlined.Home),
        MobileNavItem("Версии", "versions", Icons.Outlined.ViewList),
        MobileNavItem("Профиль", "accounts", Icons.Outlined.Person),
        MobileNavItem("Моды", "mods", Icons.Outlined.Extension),
        MobileNavItem("Настройки", "settings", Icons.Outlined.Settings)
    )
    val selected = when (currentTab) {
        "create_instance" -> "versions"
        "instance_content" -> "mods"
        "gui_editor" -> "settings"
        else -> currentTab
    }

    Surface(
        modifier = modifier.fillMaxWidth().height(82.dp),
        color = BLNavBlack,
        shadowElevation = 14.dp,
        shape = RoundedCornerShape(topStart = 20.dp, topEnd = 20.dp)
    ) {
        Column(Modifier.fillMaxSize()) {
            Box(Modifier.fillMaxWidth().height(1.dp).background(BLNavLine))
            Row(
                modifier = Modifier.fillMaxSize().padding(horizontal = 7.dp, vertical = 7.dp),
                horizontalArrangement = Arrangement.SpaceEvenly,
                verticalAlignment = Alignment.CenterVertically
            ) {
                items.forEach { item ->
                    val active = selected == item.route
                    Column(
                        modifier = Modifier.weight(1f).fillMaxHeight()
                            .clip(RoundedCornerShape(13.dp))
                            .background(if (active) BLNavSurface else Color.Transparent)
                            .clickable { onNavigate(item.route) }
                            .padding(vertical = 5.dp),
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.Center
                    ) {
                        Icon(
                            imageVector = item.icon,
                            contentDescription = item.label,
                            tint = if (active) BLNavWhite else BLNavMuted,
                            modifier = Modifier.size(20.dp)
                        )
                        Spacer(Modifier.height(3.dp))
                        Text(
                            item.label,
                            color = if (active) BLNavWhite else BLNavMuted,
                            fontSize = 10.sp,
                            fontWeight = if (active) FontWeight.Bold else FontWeight.Medium,
                            maxLines = 1
                        )
                        Spacer(Modifier.height(2.dp))
                        Box(
                            Modifier.width(13.dp).height(2.dp)
                                .clip(RoundedCornerShape(2.dp))
                                .background(if (active) BLNavWhite else Color.Transparent)
                        )
                    }
                }
            }
        }
    }
}

private data class MobileNavItem(
    val label: String,
    val route: String,
    val icon: androidx.compose.ui.graphics.vector.ImageVector
)
