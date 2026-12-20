package com.bountygaming.launchermobile

import android.content.Intent
import android.content.pm.PackageManager
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private const val MINECRAFT_PACKAGE = "com.mojang.minecraftpe"
private const val TARGET_VERSION = "1.26.51.1"

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { BountyLauncherScreen(
            installedVersion = readMinecraftVersion(),
            onLaunch = { launchMinecraft() }
        ) }
    }

    private fun readMinecraftVersion(): String? = try {
        @Suppress("DEPRECATION")
        packageManager.getPackageInfo(MINECRAFT_PACKAGE, 0).versionName
    } catch (_: PackageManager.NameNotFoundException) { null }

    private fun launchMinecraft() {
        val intent = packageManager.getLaunchIntentForPackage(MINECRAFT_PACKAGE)
        if (intent != null) {
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            startActivity(intent)
        }
    }
}

@Composable
private fun BountyLauncherScreen(installedVersion: String?, onLaunch: () -> Unit) {
    var showInfo by remember { mutableStateOf(false) }
    val dark = Color(0xFF101010)
    val panel = Color(0xFF1B1B1B)
    val white = Color(0xFFF5F5F5)
    val muted = Color(0xFF9A9A9A)

    MaterialTheme(colorScheme = darkColorScheme(
        background = dark, surface = panel, primary = white,
        onPrimary = dark, onBackground = white, onSurface = white
    )) {
        Column(
            modifier = Modifier.fillMaxSize().background(dark).padding(22.dp),
            verticalArrangement = Arrangement.SpaceBetween
        ) {
            Column(verticalArrangement = Arrangement.spacedBy(22.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(modifier = Modifier.weight(1f)) {
                        Text("BOUNTY", fontSize = 27.sp, fontWeight = FontWeight.Black, letterSpacing = 2.sp)
                        Text("LAUNCHER MOBILE", fontSize = 11.sp, color = muted, letterSpacing = 3.sp)
                    }
                    Text("BEDROCK", fontSize = 11.sp, color = muted, fontWeight = FontWeight.Bold)
                }
                HorizontalDivider(color = Color(0xFF333333))
                Text("ТВОЯ ИГРА. ТВОЙ ЗАПУСК.", fontSize = 21.sp, fontWeight = FontWeight.Bold)
                Card(
                    colors = CardDefaults.cardColors(containerColor = panel),
                    shape = RoundedCornerShape(20.dp),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                        Text("MINECRAFT BEDROCK", fontSize = 12.sp, color = muted, fontWeight = FontWeight.Bold)
                        Text("1.26.51.1", fontSize = 29.sp, fontWeight = FontWeight.ExtraBold)
                        val status = when {
                            installedVersion == null -> "Minecraft не обнаружен"
                            installedVersion == TARGET_VERSION -> "Установлена нужная версия"
                            else -> "Найдена версия: $installedVersion"
                        }
                        Text(status, fontSize = 13.sp, color = if (installedVersion == TARGET_VERSION) Color(0xFFB8E6C1) else muted)
                    }
                }
                Text(
                    "Лаунчер запускает уже установленный Minecraft. Он не скачивает, не обновляет и не подменяет файлы игры.",
                    color = muted, fontSize = 13.sp, lineHeight = 19.sp
                )
            }
            Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Button(
                    onClick = onLaunch,
                    enabled = installedVersion != null,
                    modifier = Modifier.fillMaxWidth().height(58.dp),
                    shape = RoundedCornerShape(18.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = white, contentColor = dark, disabledContainerColor = Color(0xFF444444))
                ) {
                    Text("ЗАПУСТИТЬ MINECRAFT", fontWeight = FontWeight.ExtraBold, letterSpacing = 1.sp)
                }
                OutlinedButton(
                    onClick = { showInfo = !showInfo },
                    modifier = Modifier.fillMaxWidth().height(48.dp),
                    shape = RoundedCornerShape(16.dp),
                    colors = ButtonDefaults.outlinedButtonColors(contentColor = white)
                ) { Text("О ЛАУНЧЕРЕ") }
                if (showInfo) {
                    Text("BOUNTY LAUNCHER MOBILE • Версия приложения 1.0.0\nЦелевая игра: Minecraft Bedrock 1.26.51.1", color = muted, fontSize = 12.sp)
                }
                Text("BOUNTY GAMING", modifier = Modifier.align(Alignment.CenterHorizontally), color = Color(0xFF666666), fontSize = 10.sp, letterSpacing = 2.sp)
            }
        }
    }
}
