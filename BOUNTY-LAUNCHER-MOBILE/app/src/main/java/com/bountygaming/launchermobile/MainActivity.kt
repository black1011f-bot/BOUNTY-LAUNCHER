package com.bountygaming.launchermobile

import android.content.Intent
import android.content.ActivityNotFoundException
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Bundle
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private const val MINECRAFT_PACKAGE = "com.mojang.minecraftpe"
private const val TARGET_VERSION = "1.26.51.1"
private const val RADAR_DOWNLOAD_URL = "https://github.com/black1011f-bot/BOUNTY-LAUNCHER/releases"

private data class TestItem(val title: String, val description: String)

private val testItems = listOf(
    TestItem("KillAura", "Проверка автоматических ударов и подозрительной частоты атак."),
    TestItem("Reach", "Проверка допустимой дистанции между игроками во время атаки."),
    TestItem("AimAssist", "Проверка неестественного сопровождения цели."),
    TestItem("Автокликер", "Проверка слишком ровных и частых нажатий."),
    TestItem("ESP и трассеры", "Проверка утечки серверных данных о скрытых игроках."),
    TestItem("Скорость и полёт", "Проверка серверной валидации перемещения."),
    TestItem("NoClip", "Проверка столкновений и перемещения сквозь блоки."),
    TestItem("X-Ray", "Проверка передачи клиенту лишних данных о скрытых блоках.")
)

class MainActivity : ComponentActivity() {
    private var installedVersion by mutableStateOf<String?>(null)
    private var isMinecraftInstalled by mutableStateOf(false)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        refreshMinecraftState()
        setContent {
            BountyLauncherScreen(
                installedVersion = installedVersion,
                isMinecraftInstalled = isMinecraftInstalled,
                onLaunch = { launchMinecraft() },
                onDownloadRadar = { downloadRadarAddon() }
            )
        }
    }

    override fun onResume() {
        super.onResume()
        installedVersion = readMinecraftVersion()
    }

    private fun refreshMinecraftState() {
        try {
            @Suppress("DEPRECATION")
            val info = packageManager.getPackageInfo(MINECRAFT_PACKAGE, 0)
            isMinecraftInstalled = true
            installedVersion = info.versionName ?: "Версия не определена"
        } catch (_: PackageManager.NameNotFoundException) {
            isMinecraftInstalled = false
            installedVersion = null
        } catch (_: Exception) {
            isMinecraftInstalled = false
            installedVersion = null
        }
    }

    private fun launchMinecraft() {
        val intent = packageManager.getLaunchIntentForPackage(MINECRAFT_PACKAGE)
        if (intent == null) {
            Toast.makeText(
                this,
                "Minecraft не найден. Установи игру и попробуй снова.",
                Toast.LENGTH_LONG
            ).show()
            return
        }
        try {
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            startActivity(intent)
        } catch (_: ActivityNotFoundException) {
            Toast.makeText(this, "Не удалось открыть Minecraft.", Toast.LENGTH_LONG).show()
        } catch (_: SecurityException) {
            Toast.makeText(this, "Android запретил запуск Minecraft.", Toast.LENGTH_LONG).show()
        }
    }

    private fun downloadRadarAddon() {
        try {
            startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(RADAR_DOWNLOAD_URL)))
        } catch (_: ActivityNotFoundException) {
            Toast.makeText(this, "Не удалось открыть ссылку загрузки.", Toast.LENGTH_LONG).show()
        }
    }
}

@Composable
private fun BountyLauncherScreen(
    installedVersion: String?,
    isMinecraftInstalled: Boolean,
    onLaunch: () -> Unit,
    onDownloadRadar: () -> Unit
) {
    var showInfo by remember { mutableStateOf(false) }
    var showTests by remember { mutableStateOf(false) }
    var report by remember { mutableStateOf(false) }
    val selected = remember { mutableStateMapOf<String, Boolean>() }
    val dark = Color(0xFF101010)
    val panel = Color(0xFF1B1B1B)
    val white = Color(0xFFF5F5F5)
    val muted = Color(0xFF9A9A9A)

    MaterialTheme(
        colorScheme = darkColorScheme(
            background = dark,
            surface = panel,
            primary = white,
            onPrimary = dark,
            onBackground = white,
            onSurface = white
        )
    ) {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .background(dark)
                .safeDrawingPadding()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 20.dp, vertical = 18.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Image(
                    painter = painterResource(id = R.mipmap.ic_launcher),
                    contentDescription = "Иконка BL",
                    modifier = Modifier.size(52.dp)
                )
                Spacer(Modifier.width(12.dp))
                Column(modifier = Modifier.weight(1f)) {
                    Text("BL", fontSize = 29.sp, fontWeight = FontWeight.Black, letterSpacing = 2.sp)
                    Text("MINECRAFT BEDROCK", fontSize = 10.sp, color = muted, letterSpacing = 2.sp)
                }
                Text("ANDROID", fontSize = 10.sp, color = muted, fontWeight = FontWeight.Bold)
            }

            HorizontalDivider(color = Color(0xFF333333))
            Text("ИГРОВОЙ ЦЕНТР", fontSize = 21.sp, fontWeight = FontWeight.Bold)

            Card(
                colors = CardDefaults.cardColors(containerColor = panel),
                shape = RoundedCornerShape(18.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(
                    Modifier.padding(18.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Text("MINECRAFT BEDROCK", fontSize = 11.sp, color = muted, fontWeight = FontWeight.Bold)
                    Text(TARGET_VERSION, fontSize = 27.sp, fontWeight = FontWeight.ExtraBold)
                    val status = when {
                        installedVersion == null -> "Игра не найдена"
                        installedVersion == TARGET_VERSION -> "Установлена целевая версия"
                        else -> "Установлена версия: $installedVersion"
                    }
                    Text(
                        status,
                        fontSize = 12.sp,
                        color = if (installedVersion == TARGET_VERSION) Color(0xFFB8E6C1) else muted
                    )
                }
            }

            Button(
                onClick = onLaunch,
                enabled = isMinecraftInstalled,
                modifier = Modifier.fillMaxWidth().height(54.dp),
                shape = RoundedCornerShape(15.dp),
                colors = ButtonDefaults.buttonColors(containerColor = white, contentColor = dark)
            ) {
                Text("ЗАПУСТИТЬ MINECRAFT", fontWeight = FontWeight.ExtraBold, letterSpacing = 0.5.sp)
            }

            Card(
                colors = CardDefaults.cardColors(containerColor = panel),
                shape = RoundedCornerShape(18.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(
                    Modifier.padding(16.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Text("РАДАР ИГРОКОВ", fontSize = 18.sp, fontWeight = FontWeight.ExtraBold)
                    Text("МЕТКИ НА ИГРОВОМ ЛОКАТОРЕ", fontSize = 10.sp, color = muted, fontWeight = FontWeight.Bold)
                    Text(
                        "Показывает направление и позицию других игроков, даже когда между вами стены. Это метки радара, а не контуры моделей сквозь блоки.",
                        color = muted,
                        fontSize = 12.sp,
                        lineHeight = 17.sp
                    )
                    Button(
                        onClick = onDownloadRadar,
                        modifier = Modifier.fillMaxWidth().height(48.dp),
                        shape = RoundedCornerShape(13.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = white, contentColor = dark)
                    ) {
                        Text("СКАЧАТЬ ДОПОЛНЕНИЕ РАДАРА", fontWeight = FontWeight.Bold, fontSize = 12.sp)
                    }
                    Text(
                        "После импорта включи BOUNTY PLAYER RADAR в настройках нужного мира. На сервере дополнение должен установить владелец.",
                        color = muted,
                        fontSize = 11.sp,
                        lineHeight = 15.sp
                    )
                }
            }

            OutlinedButton(
                onClick = { showTests = !showTests; report = false },
                modifier = Modifier.fillMaxWidth().height(50.dp),
                shape = RoundedCornerShape(14.dp),
                colors = ButtonDefaults.outlinedButtonColors(contentColor = white)
            ) {
                Text(
                    if (showTests) "СКРЫТЬ ИНСТРУМЕНТЫ АНТИЧИТА" else "ИНСТРУМЕНТЫ АНТИЧИТА",
                    fontWeight = FontWeight.Bold,
                    fontSize = 12.sp
                )
            }

            if (showTests) {
                Text("ТЕСТИРОВАНИЕ СВОЕГО СЕРВЕРА", fontSize = 17.sp, fontWeight = FontWeight.ExtraBold)
                Text(
                    "Отметь проверки, которые нужно провести. Это список тестов защиты, а не включатели читов.",
                    color = muted,
                    fontSize = 12.sp,
                    lineHeight = 17.sp
                )
                testItems.forEach { item ->
                    Card(
                        colors = CardDefaults.cardColors(containerColor = panel),
                        shape = RoundedCornerShape(13.dp),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Row(
                            modifier = Modifier.fillMaxWidth().padding(horizontal = 13.dp, vertical = 9.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column(
                                Modifier.weight(1f),
                                verticalArrangement = Arrangement.spacedBy(3.dp)
                            ) {
                                Text(item.title, fontWeight = FontWeight.Bold, fontSize = 13.sp)
                                Text(item.description, color = muted, fontSize = 11.sp, lineHeight = 15.sp)
                            }
                            Switch(
                                checked = selected[item.title] == true,
                                onCheckedChange = { selected[item.title] = it }
                            )
                        }
                    }
                }
                Button(
                    onClick = { report = true },
                    modifier = Modifier.fillMaxWidth().height(48.dp),
                    shape = RoundedCornerShape(13.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = white, contentColor = dark)
                ) {
                    Text("СОБРАТЬ ПЛАН ПРОВЕРКИ", fontWeight = FontWeight.Bold, fontSize = 12.sp)
                }
                if (report) {
                    val chosen = testItems.filter { selected[it.title] == true }
                    Card(
                        colors = CardDefaults.cardColors(containerColor = panel),
                        shape = RoundedCornerShape(13.dp)
                    ) {
                        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                            Text("ПЛАН ТЕСТИРОВАНИЯ", fontWeight = FontWeight.ExtraBold)
                            if (chosen.isEmpty()) {
                                Text("Сначала выбери проверки.", color = muted, fontSize = 12.sp)
                            } else {
                                Text("Выбрано пунктов: ${chosen.size}", color = muted, fontSize = 12.sp)
                                chosen.forEach { Text("• ${it.title}", fontSize = 12.sp) }
                                Text(
                                    "Проводить проверки следует только на своём сервере.",
                                    color = muted,
                                    fontSize = 11.sp
                                )
                            }
                        }
                    }
                }
            }

            OutlinedButton(
                onClick = { showInfo = !showInfo },
                modifier = Modifier.fillMaxWidth().height(44.dp),
                shape = RoundedCornerShape(13.dp),
                colors = ButtonDefaults.outlinedButtonColors(contentColor = white)
            ) {
                Text("О ПРИЛОЖЕНИИ", fontWeight = FontWeight.Bold, fontSize = 12.sp)
            }
            if (showInfo) {
                Text(
                    "BL • Версия 1.3.0\nИгра: Minecraft Bedrock",
                    color = muted,
                    fontSize = 12.sp,
                    lineHeight = 17.sp
                )
            }
            Text(
                "Лаунчер открывает установленную игру. Он не меняет игровые файлы и не обновляет Minecraft автоматически.",
                color = muted,
                fontSize = 11.sp,
                lineHeight = 16.sp
            )
            Text(
                "BL • BOUNTY GAMING",
                modifier = Modifier.align(Alignment.CenterHorizontally),
                color = Color(0xFF666666),
                fontSize = 10.sp,
                letterSpacing = 2.sp
            )
        }
    }
}
