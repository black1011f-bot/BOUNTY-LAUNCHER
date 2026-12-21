package com.bountygaming.launchermobile

import android.content.Intent
import android.content.ActivityNotFoundException
import android.net.Uri
import android.os.Bundle
import android.os.Build
import android.provider.Settings
import android.widget.Toast
import android.content.ComponentName
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.ui.res.painterResource
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Extension
import androidx.compose.material.icons.filled.Tune
import androidx.compose.material3.Icon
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
    private var overlayAllowed by mutableStateOf(false)
    private var notificationAllowed by mutableStateOf(false)
    private val picker = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) importAddon(uri)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        refresh()
        setContent {
            var showIntro by remember { mutableStateOf(true) }
            Box(Modifier.fillMaxSize()) {
                LauncherScreen(
                    version, installed, overlayAllowed, notificationAllowed,
                    ::launchGame, ::openStore, ::pickAddon,
                    ::requestOverlayPermission, ::startOverlay, ::stopOverlay,
                    ::openNotificationSettings
                )
                if (showIntro) WinterIntro(onFinished = { showIntro = false })
            }
        }
    }

    override fun onResume() {
        super.onResume()
        refresh()
        val prefs = getSharedPreferences("bl_launcher", MODE_PRIVATE)
        if (overlayAllowed && (prefs.getBoolean("overlay_enabled", false) || prefs.getBoolean("overlay_permission_pending", false))) {
            prefs.edit().putBoolean("overlay_enabled", true).putBoolean("overlay_permission_pending", false).apply()
            try { startOverlayService() } catch (_: Exception) {}
        }
    }

    private fun refresh() {
        try {
            @Suppress("DEPRECATION")
            val info = packageManager.getPackageInfo(MC, 0)
            installed = true
            version = info.versionName ?: "Версия не определена"
        } catch (_: Exception) { installed = false; version = null }
        overlayAllowed = Settings.canDrawOverlays(this)
        notificationAllowed = isNotificationAccessGranted()
    }

    private fun isNotificationAccessGranted(): Boolean {
        val expected = ComponentName(this, BLNotificationListener::class.java)
        val enabled = Settings.Secure.getString(contentResolver, "enabled_notification_listeners") ?: return false
        return enabled.split(":").any { ComponentName.unflattenFromString(it) == expected }
    }

    private fun requestOverlayPermission() {
        if (!Settings.canDrawOverlays(this)) {
            getSharedPreferences("bl_launcher", MODE_PRIVATE).edit().putBoolean("overlay_permission_pending", true).apply()
            startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName")))
        } else startOverlay()
    }

    private fun startOverlayService() {
        val intent = Intent(this, BLOverlayService::class.java)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) startForegroundService(intent)
        else startService(intent)
    }

    private fun startOverlay() {
        if (!Settings.canDrawOverlays(this)) {
            requestOverlayPermission()
            Toast.makeText(this, "Разреши показ поверх других приложений и вернись сюда.", Toast.LENGTH_LONG).show()
            return
        }
        try {
            getSharedPreferences("bl_launcher", MODE_PRIVATE).edit().putBoolean("overlay_enabled", true).apply()
            startService(Intent(this, BLOverlayService::class.java))
            Toast.makeText(this, "Кнопка BL появится поверх приложений.", Toast.LENGTH_SHORT).show()
        } catch (_: Exception) {
            Toast.makeText(this, "Не удалось запустить BL-Overlay.", Toast.LENGTH_LONG).show()
        }
    }

    private fun stopOverlay() {
        getSharedPreferences("bl_launcher", MODE_PRIVATE).edit().putBoolean("overlay_enabled", false).putBoolean("overlay_permission_pending", false).apply()
        stopService(Intent(this, BLOverlayService::class.java))
    }

    private fun openNotificationSettings() {
        startActivity(Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS))
    }

    private fun launchGame() {
        val prefs = getSharedPreferences("bl_launcher", MODE_PRIVATE)
        if (Settings.canDrawOverlays(this) && prefs.getBoolean("overlay_enabled", false)) {
            try { startService(Intent(this, BLOverlayService::class.java)) } catch (_: Exception) {}
        }
        val intent = packageManager.getLaunchIntentForPackage(MC)
        if (intent == null) { Toast.makeText(this, "Minecraft не найдена. Установи игру и вернись сюда.", Toast.LENGTH_LONG).show(); return }
        try { startActivity(intent) }
        catch (_: ActivityNotFoundException) { Toast.makeText(this, "Не удалось запустить Minecraft.", Toast.LENGTH_LONG).show() }
    }

    private fun openStore() {
        try { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(STORE))) }
        catch (_: ActivityNotFoundException) { Toast.makeText(this, "Не удалось открыть страницу Minecraft.", Toast.LENGTH_LONG).show() }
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
            Toast.makeText(this, "Файл передан Minecraft. Проверь результат импорта в игре.", Toast.LENGTH_LONG).show()
        } catch (_: Exception) {
            val chooser = Intent(Intent.ACTION_VIEW).apply { setDataAndType(uri, "*/*"); addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION) }
            try { startActivity(Intent.createChooser(chooser, "Открыть файл через Minecraft")) }
            catch (_: Exception) { Toast.makeText(this, "Не удалось открыть файл. Выбери .mcpack или .mcaddon.", Toast.LENGTH_LONG).show() }
        }
    }
}

@Composable
private fun LauncherScreen(
    version: String?, installed: Boolean, overlayAllowed: Boolean, notificationAllowed: Boolean,
    onLaunch: () -> Unit, onInstall: () -> Unit, onImport: () -> Unit,
    onOverlayPermission: () -> Unit, onStartOverlay: () -> Unit, onStopOverlay: () -> Unit,
    onNotificationSettings: () -> Unit
) {
    val bg = Color(0xFF090909)
    val panel = Color(0xFF191919)
    val white = Color(0xFFF4F4F4)
    val muted = Color(0xFF999999)
    var page by remember { mutableStateOf(0) }
    MaterialTheme(colorScheme = darkColorScheme(background = bg, surface = panel, primary = white, onPrimary = bg, onBackground = white, onSurface = white)) {
        Box(Modifier.fillMaxSize().background(bg)) {
            WinterSnow(Modifier.fillMaxSize(), density = 0.65f)
            Row(Modifier.fillMaxSize().padding(18.dp), horizontalArrangement = Arrangement.spacedBy(18.dp)) {
            Column(Modifier.width(220.dp).fillMaxHeight().background(panel, RoundedCornerShape(20.dp)).padding(18.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Image(painter = painterResource(R.drawable.ic_launcher), contentDescription = "BL-Launcher", modifier = Modifier.size(58.dp))
                AnimatedBrandTitle()
                Text("ANDROID • BEDROCK", color = muted, fontSize = 10.sp)
                HorizontalDivider(color = Color(0xFF383838))
                NavigationRailItem(selected = page == 0, onClick = { page = 0 }, icon = { Icon(Icons.Filled.PlayArrow, contentDescription = null) }, label = { Text("Играть") })
                NavigationRailItem(selected = page == 1, onClick = { page = 1 }, icon = { Icon(Icons.Filled.Extension, contentDescription = null) }, label = { Text("Дополнения") })
                NavigationRailItem(selected = page == 2, onClick = { page = 2 }, icon = { Icon(Icons.Filled.Tune, contentDescription = null) }, label = { Text("BL-Overlay") })
                Spacer(Modifier.weight(1f))
                Text("BL GAMING", color = muted, fontSize = 9.sp, letterSpacing = 1.sp)
            }
            Column(Modifier.weight(1f).fillMaxHeight(), verticalArrangement = Arrangement.spacedBy(14.dp)) {
                when (page) {
                    0 -> {
                        Text("Игровой центр", fontSize = 26.sp, fontWeight = FontWeight.Bold)
                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(14.dp)) {
                            Card(Modifier.weight(1f), colors = CardDefaults.cardColors(containerColor = panel), shape = RoundedCornerShape(20.dp)) {
                                Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Text("MINECRAFT BEDROCK", color = muted, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                    Text(version ?: "Не установлена", fontSize = 24.sp, fontWeight = FontWeight.ExtraBold)
                                    Text(if (installed) "Готова к запуску" else "Игра пока не установлена", color = muted, fontSize = 12.sp)
                                }
                            }
                            Card(Modifier.weight(1f), colors = CardDefaults.cardColors(containerColor = panel), shape = RoundedCornerShape(20.dp)) {
                                Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                    Text("Запуск игры", fontSize = 18.sp, fontWeight = FontWeight.Bold)
                                    Button(onClick = onLaunch, modifier = Modifier.fillMaxWidth().height(48.dp), enabled = installed,
                                        colors = ButtonDefaults.buttonColors(containerColor = white, contentColor = bg)) { Text("ЗАПУСТИТЬ") }
                                    OutlinedButton(onClick = onInstall, modifier = Modifier.fillMaxWidth().height(44.dp), enabled = !installed) { Text("СТРАНИЦА MINECRAFT") }
                                }
                            }
                        }
                        Text("Управляй Bedrock, дополнениями и плавающей панелью BL прямо из одного приложения.", color = muted, fontSize = 13.sp)
                    }
                    1 -> {
                        Text("Моды и текстурпаки", fontSize = 26.sp, fontWeight = FontWeight.Bold)
                        Card(colors = CardDefaults.cardColors(containerColor = panel), shape = RoundedCornerShape(20.dp)) {
                            Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                                Text("Импорт дополнений", fontSize = 18.sp, fontWeight = FontWeight.Bold)
                                Text("Выбери файл .mcpack или .mcaddon. BL передаст его Minecraft для импорта. Затем активируй набор в настройках мира.", color = muted, fontSize = 13.sp)
                                Button(onClick = onImport, modifier = Modifier.width(250.dp).height(46.dp), enabled = installed,
                                    colors = ButtonDefaults.buttonColors(containerColor = white, contentColor = bg)) { Text("ВЫБРАТЬ ФАЙЛ") }
                            }
                        }
                        Text("Ресурс-паки меняют текстуры и интерфейс, а behavior-паки добавляют игровые механики. Совместимость зависит от версии игры.", color = muted, fontSize = 12.sp)
                    }
                    else -> {
                        Text("BL-Overlay", fontSize = 26.sp, fontWeight = FontWeight.Bold)
                        Card(colors = CardDefaults.cardColors(containerColor = panel), shape = RoundedCornerShape(20.dp)) {
                            Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                                Text("Плавающая панель поверх игры", fontSize = 18.sp, fontWeight = FontWeight.Bold)
                                Text("Разреши показ поверх других приложений. После этого на экране появится круглая кнопка BL. Нажми её, чтобы открыть панель.", color = muted, fontSize = 13.sp)
                                Text(if (overlayAllowed) "Разрешение: выдано" else "Разрешение: не выдано", color = if (overlayAllowed) Color(0xFF8BD49A) else muted, fontSize = 12.sp)
                                OutlinedButton(onClick = onOverlayPermission, modifier = Modifier.fillMaxWidth()) { Text("РАЗРЕШИТЬ ПОВЕРХ ДРУГИХ") }
                                Button(onClick = onStartOverlay, enabled = overlayAllowed, modifier = Modifier.fillMaxWidth(),
                                    colors = ButtonDefaults.buttonColors(containerColor = white, contentColor = bg)) { Text("ЗАПУСТИТЬ BL-OVERLAY") }
                                OutlinedButton(onClick = onStopOverlay, modifier = Modifier.fillMaxWidth()) { Text("ЗАКРЫТЬ ПАНЕЛЬ") }
                            }
                        }
                        Card(colors = CardDefaults.cardColors(containerColor = panel), shape = RoundedCornerShape(20.dp)) {
                            Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                Text("Доступ к уведомлениям", fontSize = 18.sp, fontWeight = FontWeight.Bold)
                                Text("Необязательное разрешение Android. Пока BL-Overlay не читает и не сохраняет содержимое уведомлений.", color = muted, fontSize = 13.sp)
                                Text(if (notificationAllowed) "Доступ: выдан" else "Доступ: не выдан", color = if (notificationAllowed) Color(0xFF8BD49A) else muted, fontSize = 12.sp)
                                OutlinedButton(onClick = onNotificationSettings, modifier = Modifier.fillMaxWidth()) { Text("НАСТРОИТЬ ДОСТУП К УВЕДОМЛЕНИЯМ") }
                            }
                        }
                    }
                }
                Spacer(Modifier.weight(1f))
                Text("BL-Launcher 1.6 • Android / Bedrock", color = Color(0xFF666666), fontSize = 10.sp)
            }
        }
    }
    }
}
