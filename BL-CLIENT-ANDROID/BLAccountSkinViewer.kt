package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import com.israadev.nuxlauncher.core.models.UserAccount
import com.israadev.nuxlauncher.ui.components.PlayerSkin

/**
 * BOUNTY CLIENT account preview: actual skinview3d model with orbit drag, 360-degree
 * auto-rotation and fixed top/front/bottom camera angles.
 */
@Composable
internal fun BLAccountSkinViewer(account: UserAccount, modifier: Modifier = Modifier) {
    val context = LocalContext.current
    val viewer = remember(context, account.id) { PlayerSkin(context) }
    var ready by remember(viewer) { mutableStateOf(false) }
    var autoRotate by remember(viewer) { mutableStateOf(true) }
    val shape = RoundedCornerShape(18.dp)

    DisposableEffect(viewer) {
        onDispose { viewer.destroy() }
    }

    LaunchedEffect(ready, account.id, account.customSkinPath, account.customCapePath, account.skinModel) {
        if (ready) {
            viewer.loadAccount(account)
            viewer.startAnim("NewIdle", 0.75f)
            viewer.setAutoRotate(autoRotate, 0.7f)
            viewer.setCamera(0, 10, 52)
        }
    }

    Box(
        modifier = modifier
            .clip(shape)
            .background(Color(0xFF101318), shape)
            .border(1.dp, Color.White.copy(alpha = 0.14f), shape)
    ) {
        AndroidView(
            factory = { ctx ->
                viewer.loadWebView(ctx) {
                    ready = true
                    viewer.loadAccount(account)
                    viewer.startAnim("NewIdle", 0.75f)
                    viewer.setAutoRotate(true, 0.7f)
                    viewer.setCamera(0, 10, 52)
                }
            },
            update = {
                if (ready) viewer.loadAccount(account)
            },
            modifier = Modifier.fillMaxSize()
        )

        Row(
            modifier = Modifier.align(Alignment.TopCenter).fillMaxWidth().padding(8.dp),
            horizontalArrangement = Arrangement.End,
            verticalAlignment = Alignment.CenterVertically
        ) {
            SkinCameraButton("360°", active = autoRotate) {
                autoRotate = !autoRotate
                viewer.setAutoRotate(autoRotate, 0.7f)
            }
            Spacer(Modifier.width(5.dp))
            SkinCameraButton("Спереди") {
                autoRotate = false
                viewer.setAutoRotate(false)
                viewer.setCamera(0, 10, 52)
            }
            Spacer(Modifier.width(5.dp))
            SkinCameraButton("Сверху") {
                autoRotate = false
                viewer.setAutoRotate(false)
                viewer.setCamera(0, 86, 52)
            }
            Spacer(Modifier.width(5.dp))
            SkinCameraButton("Снизу") {
                autoRotate = false
                viewer.setAutoRotate(false)
                viewer.setCamera(0, -86, 52)
            }
        }

        Text(
            "Проведи пальцем по модели, чтобы вращать её",
            color = Color.White.copy(alpha = 0.68f),
            fontSize = 9.sp,
            modifier = Modifier.align(Alignment.BottomCenter).padding(bottom = 8.dp)
        )
    }
}

@Composable
private fun SkinCameraButton(
    label: String,
    active: Boolean = false,
    onClick: () -> Unit
) {
    val shape = RoundedCornerShape(9.dp)
    Box(
        modifier = Modifier
            .clip(shape)
            .background(if (active) Color.White else Color(0xCC171B21), shape)
            .border(1.dp, Color.White.copy(alpha = 0.20f), shape)
            .clickable(onClick = onClick)
            .padding(horizontal = 8.dp, vertical = 7.dp),
        contentAlignment = Alignment.Center
    ) {
        Text(
            label,
            color = if (active) Color(0xFF090B0E) else Color.White,
            fontSize = 9.sp
        )
    }
}
