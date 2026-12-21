package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Extension
import androidx.compose.material.icons.outlined.Home
import androidx.compose.material.icons.outlined.Person
import androidx.compose.material.icons.outlined.Settings
import androidx.compose.material.icons.outlined.Tune
import androidx.compose.material.icons.outlined.ViewList
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.R

private val BLRailBlack = Color(0xFF08090B)
private val BLRailLine = Color(0xFF292D34)
private val BLRailWhite = Color(0xFFF4F5F7)
private val BLRailMuted = Color(0xFF9299A3)

/** Keeps a PC-launcher navigation rail while remaining usable on a narrow phone in landscape. */
fun blLauncherSidebarWidth(screenWidthDp: Int): Dp =
    if (screenWidthDp < 900) 72.dp else 188.dp

@Composable
fun BLLauncherSidebar(
    currentTab: String,
    width: Dp,
    modifier: Modifier = Modifier,
    onNavigate: (String) -> Unit
) {
    val context = LocalContext.current
    val appVersion = remember(context) {
        runCatching {
            context.packageManager.getPackageInfo(context.packageName, 0).versionName
        }.getOrNull()?.let { "v$it" } ?: "BL-CLIENT"
    }
    val compact = width < 100.dp
    val selected = when (currentTab) {
        "instance_content" -> "instance_content"
        "gui_editor" -> "gui_editor"
        else -> currentTab
    }

    Column(
        modifier = modifier
            .width(width)
            .fillMaxHeight()
            .background(BLRailBlack)
            .border(1.dp, BLRailLine),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        if (compact) {
            Column(
                Modifier.fillMaxWidth().padding(top = 14.dp, bottom = 12.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(6.dp)
            ) {
                Image(
                    painter = painterResource(R.drawable.bl_client_icon),
                    contentDescription = "BL-Client",
                    modifier = Modifier.size(37.dp).clip(RoundedCornerShape(9.dp))
                )
                Text("BL", color = BLRailWhite, fontSize = 10.sp, fontWeight = FontWeight.Black,
                    letterSpacing = 1.3.sp)
            }
        } else {
            Row(
                Modifier.fillMaxWidth().height(72.dp).padding(horizontal = 15.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(11.dp)
            ) {
                Image(
                    painter = painterResource(R.drawable.bl_client_icon),
                    contentDescription = "BL-Client",
                    modifier = Modifier.size(39.dp).clip(RoundedCornerShape(9.dp))
                )
                Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Text("BL-CLIENT", color = BLRailWhite, fontSize = 14.sp,
                        fontWeight = FontWeight.Black, letterSpacing = 1.1.sp)
                    Text("MINECRAFT JAVA", color = BLRailMuted, fontSize = 8.sp,
                        fontWeight = FontWeight.Bold, letterSpacing = 1.2.sp)
                }
            }
        }

        Box(Modifier.fillMaxWidth().padding(horizontal = 12.dp).height(1.dp).background(BLRailLine))
        Spacer(Modifier.height(13.dp))

        val items = listOf(
            RailItem("Главная", "home", Icons.Outlined.Home),
            RailItem("Версии", "create_instance", Icons.Outlined.ViewList),
            RailItem("Моды", "mods", Icons.Outlined.Extension),
            RailItem("Контент", "instance_content", Icons.Outlined.ViewList),
            RailItem("Аккаунты", "accounts", Icons.Outlined.Person),
            RailItem("Управление", "gui_editor", Icons.Outlined.Tune),
            RailItem("Настройки", "settings", Icons.Outlined.Settings)
        )

        Column(
            modifier = Modifier.weight(1f).fillMaxWidth()
                .verticalScroll(rememberScrollState()),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            items.forEach { item ->
                val active = selected == item.route ||
                    (selected == "instance_content" && item.route == "instance_content")
                BLRailItem(
                    item = item,
                    compact = compact,
                    selected = active,
                    onClick = { onNavigate(item.route) }
                )
                Spacer(Modifier.height(if (compact) 2.dp else 4.dp))
            }
        }
        Box(Modifier.fillMaxWidth().padding(horizontal = 12.dp).height(1.dp).background(BLRailLine))
        Column(
            Modifier.fillMaxWidth().padding(horizontal = 10.dp, vertical = 13.dp),
            horizontalAlignment = if (compact) Alignment.CenterHorizontally else Alignment.Start,
            verticalArrangement = Arrangement.spacedBy(3.dp)
        ) {
            Text(appVersion, color = BLRailWhite, fontSize = 10.sp, fontWeight = FontWeight.Bold)
            if (!compact) {
                Text("Bounty Gaming", color = BLRailMuted, fontSize = 9.sp,
                    maxLines = 1, overflow = TextOverflow.Ellipsis)
            }
        }
    }
}

private data class RailItem(
    val title: String,
    val route: String,
    val icon: androidx.compose.ui.graphics.vector.ImageVector
)

@Composable
private fun BLRailItem(
    item: RailItem,
    compact: Boolean,
    selected: Boolean,
    onClick: () -> Unit
) {
    val foreground = if (selected) Color(0xFF08090B) else BLRailWhite
    val background = if (selected) BLRailWhite else Color.Transparent
    val shape = RoundedCornerShape(9.dp)

    if (compact) {
        Column(
            Modifier.fillMaxWidth().padding(horizontal = 5.dp)
                .height(45.dp).clip(shape).background(background).clickable(onClick = onClick),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center
        ) {
            Icon(item.icon, contentDescription = item.title, tint = foreground, modifier = Modifier.size(19.dp))
            Spacer(Modifier.height(3.dp))
            Text(item.title, color = foreground, fontSize = 8.sp, fontWeight = FontWeight.Bold,
                maxLines = 1, overflow = TextOverflow.Clip)
        }
    } else {
        Row(
            Modifier.fillMaxWidth().padding(horizontal = 9.dp)
                .height(43.dp).clip(shape).background(background).clickable(onClick = onClick)
                .padding(horizontal = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Icon(item.icon, contentDescription = item.title, tint = foreground, modifier = Modifier.size(18.dp))
            Text(item.title, color = foreground, fontSize = 11.sp,
                fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
    }
}
