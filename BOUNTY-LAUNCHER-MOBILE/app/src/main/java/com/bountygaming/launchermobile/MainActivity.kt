package com.bountygaming.launchermobile

import android.content.Intent
import android.content.ActivityNotFoundException
import android.net.Uri
import android.os.Bundle
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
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

private const val MC = "com.mojang.minecraftpe"
private const val STORE = "https://play.google.com/store/apps/details?id=com.mojang.minecraftpe"

class MainActivity : ComponentActivity() {
    private var version by mutableStateOf<String?>(null)
    private var installed by mutableStateOf(false)
    private val picker = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) importAddon(uri)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        refresh()
        setContent { LauncherScreen(version, installed, ::launchGame, ::openStore, ::pickAddon) }
    }
    override fun onResume() { super.onResume(); refresh() }

    private fun refresh() {
        try {
            @Suppress("DEPRECATION")
            val info = packageManager.getPackageInfo(MC, 0)
            installed = true
            version = info.versionName ?: "Версия не определена"
        } catch (_: Exception) { installed = false; version = null }
    }

    private fun launchGame() {
        val intent = packageManager.getLaunchIntentForPackage(MC)
        if (intent == null) { Toast.makeText(this, "Minecraft не найден.", Toast.LENGTH_LONG).show(); return }
        try { startActivity(intent) }
        catch (_: ActivityNotFoundException) { Toast.makeText(this, "Не удалось запустить Minecraft.", Toast.LENGTH_LONG).show() }
    }

    private fun openStore() {
        try { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(STORE))) }
        catch (_: ActivityNotFoundException) { Toast.makeText(this, "Не удалось открыть Google Play.", Toast.LENGTH_LONG).show() }
    }

    private fun pickAddon() {
        if (!installed) { Toast.makeText(this, "Сначала установи Minecraft.", Toast.LENGTH_LONG).show(); return }
        picker.launch(arrayOf("*/*"))
    }

    private fun importAddon(uri: Uri) {
        val mime = contentResolver.getType(uri) ?: "application/octet-stream"
        val intent = Intent(Intent.ACTION_VIEW).apply {
            setDataAndType(uri, mime); setPackage(MC); addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        try {
            startActivity(intent)
            Toast.makeText(this, "Файл передан Minecraft. Проверь сообщение об успешном импорте.", Toast.LENGTH_LONG).show()
        } catch (_: Exception) {
            val chooser = Intent(Intent.ACTION_VIEW).apply { setDataAndType(uri, "*/*"); addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION) }
            try { startActivity(Intent.createChooser(chooser, "Открыть через Minecraft")) }
            catch (_: Exception) { Toast.makeText(this, "Не удалось открыть файл. Выбери .mcpack или .mcaddon.", Toast.LENGTH_LONG).show() }
        }
    }
}

@Composable
private fun LauncherScreen(
    version: String?, installed: Boolean,
    onLaunch: () -> Unit, onInstall: () -> Unit, onImport: () -> Unit
) {
    val bg = Color(0xFF090909)
    val panel = Color(0xFF191919)
    val white = Color(0xFFF4F4F4)
    val muted = Color(0xFF999999)
    var page by remember { mutableStateOf(0) }
    MaterialTheme(colorScheme = darkColorScheme(background = bg, surface = panel, primary = white, onPrimary = bg, onBackground = white, onSurface = white)) {
        Row(Modifier.fillMaxSize().background(bg).padding(18.dp), horizontalArrangement = Arrangement.spacedBy(18.dp)) {
            Column(Modifier.width(220.dp).fillMaxHeight().background(panel, RoundedCornerShape(18.dp)).padding(18.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Text("BL", fontSize = 34.sp, fontWeight = FontWeight.Black, letterSpacing = 2.sp)
                Text("BL-Launcher", fontSize = 17.sp, fontWeight = FontWeight.Bold)
                Text("VERSION 1.0", color = muted, fontSize = 10.sp)
                HorizontalDivider(color = Color(0xFF383838))
                NavigationRailItem(selected = page == 0, onClick = { page = 0 }, icon = { Text("▶") }, label = { Text("Играть") })
                NavigationRailItem(selected = page == 1, onClick = { page = 1 }, icon = { Text("▦") }, label = { Text("Дополнения") })
                NavigationRailItem(selected = page == 2, onClick = { page = 2 }, icon = { Text("⚙") }, label = { Text("Интерфейс") })
                Spacer(Modifier.weight(1f))
                Text("BOUNTY GAMING", color = muted, fontSize = 9.sp, letterSpacing = 1.sp)
            }
            Column(Modifier.weight(1f).fillMaxHeight(), verticalArrangement = Arrangement.spacedBy(14.dp)) {
                when (page) {
                    0 -> {
                        Text("Игровой центр", fontSize = 26.sp, fontWeight = FontWeight.Bold)
                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(14.dp)) {
                            Card(Modifier.weight(1f), colors = CardDefaults.cardColors(containerColor = panel), shape = RoundedCornerShape(16.dp)) {
                                Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Text("MINECRAFT BEDROCK", color = muted, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                    Text(version ?: "Не установлена", fontSize = 24.sp, fontWeight = FontWeight.ExtraBold)
                                    Text(if (installed) "Игра обнаружена" else "Minecraft не найден", color = muted, fontSize = 12.sp)
                                }
                            }
                            Card(Modifier.weight(1f), colors = CardDefaults.cardColors(containerColor = panel), shape = RoundedCornerShape(16.dp)) {
                                Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                    Text("Запуск игры", fontSize = 18.sp, fontWeight = FontWeight.Bold)
                                    Button(onClick = onLaunch, modifier = Modifier.fillMaxWidth().height(48.dp), enabled = installed, colors = ButtonDefaults.buttonColors(containerColor = white, contentColor = bg)) { Text("ЗАПУСТИТЬ") }
                                    OutlinedButton(onClick = onInstall, modifier = Modifier.fillMaxWidth().height(44.dp), enabled = !installed) { Text("ОТКРЫТЬ GOOGLE PLAY") }
                                }
                            }
                        }
                        Text("На Android BL управляет официальной Minecraft Bedrock. Java Edition и Java-моды здесь не поддерживаются.", color = muted, fontSize = 12.sp)
                    }
                    1 -> {
                        Text("Моды и текстурпаки", fontSize = 26.sp, fontWeight = FontWeight.Bold)
                        Card(colors = CardDefaults.cardColors(containerColor = panel), shape = RoundedCornerShape(16.dp)) {
                            Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                                Text("Импорт Bedrock Add-ons", fontSize = 18.sp, fontWeight = FontWeight.Bold)
                                Text("Выбирай .mcpack или .mcaddon. BL передаст файл Minecraft для штатного импорта. После импорта активируй набор в настройках мира.", color = muted, fontSize = 13.sp)
                                Button(onClick = onImport, modifier = Modifier.width(250.dp).height(46.dp), enabled = installed, colors = ButtonDefaults.buttonColors(containerColor = white, contentColor = bg)) { Text("ИМПОРТИРОВАТЬ ПАК") }
                            }
                        }
                        Text("Ресурс-паки меняют текстуры и интерфейс; behavior-паки могут добавлять игровые механики. Совместимость зависит от версии Bedrock.", color = muted, fontSize = 12.sp)
                    }
                    else -> {
                        Text("Игровой интерфейс", fontSize = 26.sp, fontWeight = FontWeight.Bold)
                        Card(colors = CardDefaults.cardColors(containerColor = panel), shape = RoundedCornerShape(16.dp)) {
                            Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                Text("Формат 4:9", fontSize = 19.sp, fontWeight = FontWeight.Bold)
                                Text("Настройка внутриигрового HUD и масштаба на Bedrock выполняется через совместимые ресурс-паки. Сам лаунчер не может менять HUD игры напрямую.", color = muted, fontSize = 13.sp)
                                Text("Импортируй подходящий UI/resource pack во вкладке «Дополнения», затем включи его в настройках мира.", color = muted, fontSize = 12.sp)
                            }
                        }
                    }
                }
                Spacer(Modifier.weight(1f))
                Text("BL-Launcher 1.0  •  Android / Bedrock", color = Color(0xFF666666), fontSize = 10.sp)
            }
        }
    }
}