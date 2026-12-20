package com.bountygaming.launchermobile

import android.content.Intent
import android.content.ActivityNotFoundException
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Bundle
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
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

private const val MC = "com.mojang.minecraftpe"
private const val STORE = "https://play.google.com/store/apps/details?id=com.mojang.minecraftpe"

class MainActivity : ComponentActivity() {
    private var version by mutableStateOf<String?>(null)
    private var installed by mutableStateOf(false)
    private val filePicker = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) importAddon(uri)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        refresh()
        setContent {
            LauncherScreen(version, installed, ::launchGame, ::openStore, ::pickAddon)
        }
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
        if (intent == null) {
            Toast.makeText(this, "Minecraft не найден.", Toast.LENGTH_LONG).show()
            return
        }
        try { startActivity(intent) }
        catch (_: ActivityNotFoundException) {
            Toast.makeText(this, "Не удалось запустить Minecraft.", Toast.LENGTH_LONG).show()
        }
    }

    private fun openStore() {
        try { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(STORE))) }
        catch (_: ActivityNotFoundException) {
            Toast.makeText(this, "Не удалось открыть Google Play.", Toast.LENGTH_LONG).show()
        }
    }

    private fun pickAddon() {
        if (!installed) {
            Toast.makeText(this, "Сначала установи Minecraft.", Toast.LENGTH_LONG).show()
            return
        }
        filePicker.launch(arrayOf("*/*"))
    }

    private fun importAddon(uri: Uri) {
        val intent = Intent(Intent.ACTION_VIEW).apply {
            setDataAndType(uri, contentResolver.getType(uri) ?: "application/octet-stream")
            setPackage(MC)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        try {
            startActivity(intent)
            Toast.makeText(this, "Файл передан Minecraft для импорта.", Toast.LENGTH_LONG).show()
        } catch (_: Exception) {
            val chooser = Intent(Intent.ACTION_VIEW).apply {
                setDataAndType(uri, "*/*")
                addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            }
            try { startActivity(Intent.createChooser(chooser, "Открыть файл через Minecraft")) }
            catch (_: Exception) {
                Toast.makeText(this, "Не удалось открыть файл. Попробуй .mcpack или .mcaddon.", Toast.LENGTH_LONG).show()
            }
        }
    }
}

@Composable
private fun LauncherScreen(
    version: String?, installed: Boolean,
    onLaunch: () -> Unit, onInstall: () -> Unit, onImport: () -> Unit
) {
    val bg = Color(0xFF101010)
    val panel = Color(0xFF1B1B1B)
    val white = Color(0xFFF5F5F5)
    val muted = Color(0xFF9A9A9A)
    MaterialTheme(colorScheme = darkColorScheme(
        background = bg, surface = panel, primary = white,
        onPrimary = bg, onBackground = white, onSurface = white
    )) {
        Column(
            Modifier.fillMaxSize().background(bg).safeDrawingPadding()
                .verticalScroll(rememberScrollState()).padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            Column {
                Text("BL", fontSize = 32.sp, fontWeight = FontWeight.Black, letterSpacing = 2.sp)
                Text("MINECRAFT LAUNCHER • ANDROID", fontSize = 10.sp, color = muted)
            }
            HorizontalDivider(color = Color(0xFF333333))
            Text("ИГРОВОЙ ЦЕНТР", fontSize = 21.sp, fontWeight = FontWeight.Bold)
            Card(colors = CardDefaults.cardColors(containerColor = panel), shape = RoundedCornerShape(18.dp)) {
                Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("MINECRAFT BEDROCK", fontSize = 11.sp, color = muted, fontWeight = FontWeight.Bold)
                    Text(version ?: "Не установлена", fontSize = 25.sp, fontWeight = FontWeight.ExtraBold)
                    Text(if (installed) "Игра обнаружена на устройстве" else "Minecraft не найден",
                        fontSize = 12.sp, color = muted)
                }
            }
            Button(onLaunch, enabled = installed, Modifier.fillMaxWidth().height(54.dp),
                shape = RoundedCornerShape(15.dp),
                colors = ButtonDefaults.buttonColors(containerColor = white, contentColor = bg)) {
                Text("ЗАПУСТИТЬ MINECRAFT", fontWeight = FontWeight.ExtraBold)
            }
            OutlinedButton(onInstall, enabled = !installed, Modifier.fillMaxWidth().height(48.dp),
                shape = RoundedCornerShape(14.dp), colors = ButtonDefaults.outlinedButtonColors(contentColor = white)) {
                Text("УСТАНОВИТЬ ИЗ GOOGLE PLAY", fontWeight = FontWeight.Bold, fontSize = 12.sp)
            }
            Text("МОДЫ И ДОПОЛНЕНИЯ", fontSize = 19.sp, fontWeight = FontWeight.ExtraBold)
            Card(colors = CardDefaults.cardColors(containerColor = panel), shape = RoundedCornerShape(18.dp)) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text("Импорт Bedrock-файлов", fontWeight = FontWeight.Bold, fontSize = 15.sp)
                    Text("Выбери .mcpack или .mcaddon в памяти телефона. BL передаст файл Minecraft для штатного импорта.",
                        color = muted, fontSize = 12.sp, lineHeight = 17.sp)
                    Button(onImport, enabled = installed, Modifier.fillMaxWidth().height(48.dp),
                        shape = RoundedCornerShape(13.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = white, contentColor = bg)) {
                        Text("ДОБАВИТЬ МОД / ADDON", fontWeight = FontWeight.Bold, fontSize = 12.sp)
                    }
                    Text("После импорта активируй дополнение в настройках нужного мира.",
                        color = muted, fontSize = 11.sp)
                }
            }
            Card(colors = CardDefaults.cardColors(containerColor = panel), shape = RoundedCornerShape(18.dp)) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text("ДАЛЬШЕ В BL", fontWeight = FontWeight.Bold, fontSize = 12.sp)
                    Text("• Каталог установленных дополнений\n• Включение и отключение наборов\n• Профили модов для миров\n• Игровой оверлей: FPS, ping и память",
                        color = muted, fontSize = 12.sp, lineHeight = 19.sp)
                }
            }
            Text("BL не распространяет платную копию Minecraft. Установка игры выполняется через официальный магазин.",
                color = muted, fontSize = 11.sp, lineHeight = 16.sp)
            Text("BL • BOUNTY GAMING", Modifier.align(Alignment.CenterHorizontally),
                color = Color(0xFF666666), fontSize = 10.sp, letterSpacing = 2.sp)
        }
    }
}
