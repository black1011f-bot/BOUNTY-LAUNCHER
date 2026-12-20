package com.bountygaming.launchermobile

import android.content.Intent
import android.content.ActivityNotFoundException
import android.widget.Toast
import android.content.pm.PackageManager
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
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
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private const val MINECRAFT_PACKAGE = "com.mojang.minecraftpe"
private const val TARGET_VERSION = "1.26.51.1"

private data class TestItem(val title: String, val description: String)

private val testItems = listOf(
    TestItem("Проверка KillAura", "Проверьте, фиксирует ли сервер слишком частые и автоматические удары."),
    TestItem("Проверка Reach", "Проверьте серверную дистанцию удара на контролируемом PvP-тесте."),
    TestItem("Проверка AimAssist", "Сравните обычное наведение и подозрительно стабильное сопровождение цели."),
    TestItem("Проверка автокликера", "Проверьте ограничения частоты атак и реакцию защиты на ровные интервалы."),
    TestItem("Проверка ESP и трассеров", "Проверьте, не раскрывает ли сервер лишние данные о скрытых игроках."),
    TestItem("Проверка скорости и полёта", "Проверьте серверную валидацию перемещения и вертикальной скорости."),
    TestItem("Проверка NoClip", "Проверьте столкновения и запрет перемещения сквозь блоки."),
    TestItem("Проверка X-Ray", "Проверьте, не отправляет ли сервер клиенту лишние данные о скрытых блоках.")
)

class MainActivity : ComponentActivity() {
    private var installedVersion by mutableStateOf<String?>(null)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        installedVersion = readMinecraftVersion()
        setContent {
            BountyLauncherScreen(
                installedVersion = installedVersion,
                onLaunch = { launchMinecraft() }
            )
        }
    }

    override fun onResume() {
        super.onResume()
        installedVersion = readMinecraftVersion()
    }

    private fun readMinecraftVersion(): String? = try {
        @Suppress("DEPRECATION")
        packageManager.getPackageInfo(MINECRAFT_PACKAGE, 0).versionName
    } catch (_: PackageManager.NameNotFoundException) { null }

    private fun launchMinecraft() {
        val intent = packageManager.getLaunchIntentForPackage(MINECRAFT_PACKAGE)
        if (intent == null) {
            Toast.makeText(this, "Не удалось открыть Minecraft. Проверь, что игра установлена и включена.", Toast.LENGTH_LONG).show()
            return
        }
        try {
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            startActivity(intent)
        } catch (_: ActivityNotFoundException) {
            Toast.makeText(this, "Не найден экран запуска Minecraft.", Toast.LENGTH_LONG).show()
        } catch (_: SecurityException) {
            Toast.makeText(this, "Android запретил запуск Minecraft.", Toast.LENGTH_LONG).show()
        }
    }
}

@Composable
private fun BountyLauncherScreen(installedVersion: String?, onLaunch: () -> Unit) {
    var showInfo by remember { mutableStateOf(false) }
    var showTests by remember { mutableStateOf(false) }
    var report by remember { mutableStateOf(false) }
    val selected = remember { mutableStateMapOf<String, Boolean>() }
    val dark = Color(0xFF101010)
    val panel = Color(0xFF1B1B1B)
    val white = Color(0xFFF5F5F5)
    val muted = Color(0xFF9A9A9A)

    MaterialTheme(colorScheme = darkColorScheme(
        background = dark, surface = panel, primary = white,
        onPrimary = dark, onBackground = white, onSurface = white
    )) {
        Column(
            modifier = Modifier.fillMaxSize().background(dark).safeDrawingPadding().verticalScroll(rememberScrollState()).padding(22.dp),
            verticalArrangement = Arrangement.spacedBy(18.dp)
        ) {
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
                    Text(TARGET_VERSION, fontSize = 29.sp, fontWeight = FontWeight.ExtraBold)
                    val status = when {
                        installedVersion == null -> "Minecraft не обнаружен"
                        installedVersion == TARGET_VERSION -> "Установлена нужная версия"
                        else -> "Найдена версия: $installedVersion"
                    }
                    Text(status, fontSize = 13.sp, color = if (installedVersion == TARGET_VERSION) Color(0xFFB8E6C1) else muted)
                }
            }

            Button(
                onClick = onLaunch,
                enabled = installedVersion != null,
                modifier = Modifier.fillMaxWidth().height(56.dp),
                shape = RoundedCornerShape(17.dp),
                colors = ButtonDefaults.buttonColors(containerColor = white, contentColor = dark)
            ) { Text("ЗАПУСТИТЬ MINECRAFT", fontWeight = FontWeight.ExtraBold, letterSpacing = 1.sp) }

            OutlinedButton(
                onClick = { showTests = !showTests; report = false },
                modifier = Modifier.fillMaxWidth().height(52.dp),
                shape = RoundedCornerShape(16.dp),
                colors = ButtonDefaults.outlinedButtonColors(contentColor = white)
            ) { Text(if (showTests) "СКРЫТЬ ТЕСТОВУЮ ПАНЕЛЬ" else "BOUNTY • ТЕСТЫ PvP И АНТИЧИТА", fontWeight = FontWeight.Bold) }

            if (showTests) {
                Text("ПРОВЕРКА СВОЕГО СЕРВЕРА", fontSize = 18.sp, fontWeight = FontWeight.ExtraBold)
                Text(
                    "Выберите проверки для своего сервера. Это план тестирования защиты, а не работающие читы: лаунчер не внедряется в Minecraft и не меняет игровой клиент.",
                    color = muted, fontSize = 12.sp, lineHeight = 17.sp
                )
                testItems.forEach { item ->
                    Card(
                        colors = CardDefaults.cardColors(containerColor = panel),
                        shape = RoundedCornerShape(14.dp),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Row(
                            modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 10.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                Text(item.title, fontWeight = FontWeight.Bold, fontSize = 14.sp)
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
                    modifier = Modifier.fillMaxWidth().height(50.dp),
                    shape = RoundedCornerShape(15.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = white, contentColor = dark)
                ) { Text("СФОРМИРОВАТЬ ПЛАН ПРОВЕРКИ", fontWeight = FontWeight.Bold) }
                if (report) {
                    val chosen = testItems.filter { selected[it.title] == true }
                    Card(colors = CardDefaults.cardColors(containerColor = panel), shape = RoundedCornerShape(14.dp)) {
                        Column(Modifier.padding(15.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                            Text("ПЛАН ТЕСТИРОВАНИЯ", fontWeight = FontWeight.ExtraBold)
                            if (chosen.isEmpty()) {
                                Text("Вы пока не выбрали проверки.", color = muted, fontSize = 12.sp)
                            } else {
                                Text("Выбрано проверок: ${chosen.size}", color = muted, fontSize = 12.sp)
                                chosen.forEach { Text("• ${it.title}", fontSize = 12.sp) }
                                Text("Проводите тесты только на своём сервере и фиксируйте, какие действия сервер обнаружил и заблокировал.", color = muted, fontSize = 11.sp)
                            }
                        }
                    }
                }
            }

            OutlinedButton(
                onClick = { showInfo = !showInfo },
                modifier = Modifier.fillMaxWidth().height(46.dp),
                shape = RoundedCornerShape(15.dp),
                colors = ButtonDefaults.outlinedButtonColors(contentColor = white)
            ) { Text("О ЛАУНЧЕРЕ") }
            if (showInfo) {
                Text(
                    "BOUNTY LAUNCHER MOBILE • Версия приложения 1.1.0\nЦелевая игра: Minecraft Bedrock 1.26.51.1",
                    color = muted, fontSize = 12.sp
                )
            }
            Text(
                "Лаунчер запускает установленный Minecraft и не скачивает, не обновляет и не подменяет файлы игры.",
                color = muted, fontSize = 12.sp, lineHeight = 17.sp
            )
            Text("BOUNTY GAMING", modifier = Modifier.align(Alignment.CenterHorizontally), color = Color(0xFF666666), fontSize = 10.sp, letterSpacing = 2.sp)
        }
    }
}
