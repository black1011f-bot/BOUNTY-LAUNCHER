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
    val bg = Color(0xFF08090B)
    val rail = Color(0xFF111317)
    val card = Color(0xFF171A20)
    val line = Color(0xFF292E37)
    val white = Color(0xFFF4F6F8)
    val muted = Color(0xFF9AA3AF)
    val accent = Color(0xFFE7EDF5)
    var page by remember { mutableStateOf(0) }

    MaterialTheme(colorScheme = darkColorScheme(
        background = bg, surface = card, primary = accent,
        onPrimary = bg, onBackground = white, onSurface = white
    )) {
        Row(
            Modifier.fillMaxSize().background(bg).padding(14.dp),
            horizontalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Column(
                Modifier.width(166.dp).fillMaxHeight()
                    .background(rail, RoundedCornerShape(22.dp)).padding(14.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Image(
                    painter = painterResource(R.drawable.ic_launcher),
                    contentDescription = "BOUNTY LAUNCHER",
                    modifier = Modifier.size(58.dp)
                )
                Text("BOUNTY", fontSize = 17.sp, fontWeight = FontWeight.Black, color = white, letterSpacing = 1.sp)
                Text("LAUNCHER  /  BEDROCK", fontSize = 8.sp, color = muted, letterSpacing = 1.sp)
                HorizontalDivider(color = line, modifier = Modifier.padding(vertical = 5.dp))
                NavigationRailItem(
                    selected = page == 0, onClick = { page = 0 },
                    icon = { Icon(Icons.Filled.PlayArrow, contentDescription = null) },
                    label = { Text("Главная", fontSize = 11.sp) }
                )
                NavigationRailItem(
                    selected = page == 1, onClick = { page = 1 },
                    icon = { Icon(Icons.Filled.Extension, contentDescription = null) },
                    label = { Text("Функции", fontSize = 11.sp) }
                )
                NavigationRailItem(
                    selected = page == 2, onClick = { page = 2 },
                    icon = { Icon(Icons.Filled.Tune, contentDescription = null) },
                    label = { Text("Оверлей", fontSize = 11.sp) }
                )
                Spacer(Modifier.weight(1f))
                Text("BL GAMING", color = muted, fontSize = 9.sp, letterSpacing = 2.sp)
                Text("ANDROID  •  ${Build.VERSION.RELEASE}", color = Color(0xFF68717D), fontSize = 8.sp)
            }

            Column(Modifier.weight(1f).fillMaxHeight(), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text(
                            when (page) { 0 -> "Игровой центр"; 1 -> "Игровые функции"; else -> "BL Overlay" },
                            fontSize = 24.sp, fontWeight = FontWeight.Bold, color = white
                        )
                        Text("Управление Minecraft Bedrock", fontSize = 11.sp, color = muted)
                    }
                    Text(
                        if (installed) "MINECRAFT НАЙДЕНА" else "MINECRAFT НЕ УСТАНОВЛЕНА",
                        fontSize = 9.sp, color = if (installed) Color(0xFF9ED9AE) else muted,
                        modifier = Modifier.background(card, RoundedCornerShape(20.dp)).padding(horizontal = 12.dp, vertical = 8.dp)
                    )
                }

                when (page) {
                    0 -> {
                        Row(Modifier.fillMaxWidth().weight(1f), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                            Card(Modifier.weight(1f).fillMaxHeight(), colors = CardDefaults.cardColors(containerColor = card), shape = RoundedCornerShape(20.dp)) {
                                Column(Modifier.fillMaxSize().padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                    Text("MINECRAFT BEDROCK", color = muted, fontSize = 10.sp, letterSpacing = 1.sp)
                                    Text(version ?: "Не установлена", color = white, fontSize = 22.sp, fontWeight = FontWeight.Bold)
                                    Text(if (installed) "Игра готова к запуску" else "Установи Minecraft, чтобы продолжить", color = muted, fontSize = 11.sp)
                                    Spacer(Modifier.weight(1f))
                                    Button(
                                        onClick = onLaunch, enabled = installed,
                                        modifier = Modifier.fillMaxWidth().height(46.dp),
                                        colors = ButtonDefaults.buttonColors(containerColor = white, contentColor = bg)
                                    ) { Text("ЗАПУСТИТЬ ИГРУ", fontWeight = FontWeight.Bold) }
                                    OutlinedButton(onClick = onInstall, enabled = !installed, modifier = Modifier.fillMaxWidth()) {
                                        Text("ОТКРЫТЬ GOOGLE PLAY")
                                    }
                                }
                            }
                            Card(Modifier.weight(1f).fillMaxHeight(), colors = CardDefaults.cardColors(containerColor = card), shape = RoundedCornerShape(20.dp)) {
                                Column(Modifier.fillMaxSize().padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                    Text("БЫСТРЫЙ ДОСТУП", color = muted, fontSize = 10.sp, letterSpacing = 1.sp)
                                    Text("BL Overlay", color = white, fontSize = 21.sp, fontWeight = FontWeight.Bold)
                                    Text("Плавающая панель поверх Minecraft. Её можно открыть, переместить и выключить отдельно.", color = muted, fontSize = 12.sp)
                                    Spacer(Modifier.weight(1f))
                                    Button(
                                        onClick = onStartOverlay, enabled = overlayAllowed,
                                        modifier = Modifier.fillMaxWidth().height(46.dp),
                                        colors = ButtonDefaults.buttonColors(containerColor = white, contentColor = bg)
                                    ) { Text("ВКЛЮЧИТЬ ОВЕРЛЕЙ") }
                                    OutlinedButton(onClick = { page = 2 }, modifier = Modifier.fillMaxWidth()) {
                                        Text("НАСТРОЙКИ ОВЕРЛЕЯ")
                                    }
                                }
                            }
                        }
                        Text("Версия приложения 1.7  •  Android / Bedrock", color = Color(0xFF65707D), fontSize = 9.sp)
                    }
                    1 -> {
                        Row(Modifier.fillMaxWidth().weight(1f), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                FeatureCard("ВИЗУАЛЬНЫЕ ФУНКЦИИ", "HUD, координаты и индикаторы", "Требуется совместимый ресурс-пак или аддон.")
                                FeatureCard("ИГРОВЫЕ МЕХАНИКИ", "Передвижение и способности", "Работают только если их добавляет установленный behavior-пак.")
                            }
                            Card(Modifier.weight(1f).fillMaxHeight(), colors = CardDefaults.cardColors(containerColor = card), shape = RoundedCornerShape(20.dp)) {
                                Column(Modifier.fillMaxSize().padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                    Text("БИБЛИОТЕКА ДОПОЛНЕНИЙ", color = muted, fontSize = 10.sp, letterSpacing = 1.sp)
                                    Text("Импорт пакетов", fontSize = 21.sp, fontWeight = FontWeight.Bold)
                                    Text("BL передаст .mcpack или .mcaddon в Minecraft. После импорта включи набор в настройках мира.", color = muted, fontSize = 12.sp)
                                    Spacer(Modifier.weight(1f))
                                    Button(onClick = onImport, enabled = installed, modifier = Modifier.fillMaxWidth().height(46.dp),
                                        colors = ButtonDefaults.buttonColors(containerColor = white, contentColor = bg)) {
                                        Text("ИМПОРТИРОВАТЬ АДДОН")
                                    }
                                }
                            }
                        }
                        Text("BL не внедряет код в Minecraft и не обходит защиту серверов. Функции подключаются через совместимые Bedrock-пакеты.", color = muted, fontSize = 9.sp)
                    }
                    else -> {
                        Row(Modifier.fillMaxWidth().weight(1f), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                            Card(Modifier.weight(1.2f).fillMaxHeight(), colors = CardDefaults.cardColors(containerColor = card), shape = RoundedCornerShape(20.dp)) {
                                Column(Modifier.fillMaxSize().padding(18.dp), verticalArrangement = Arrangement.spacedBy(11.dp)) {
                                    Text("ПЛАВАЮЩАЯ ПАНЕЛЬ", color = muted, fontSize = 10.sp, letterSpacing = 1.sp)
                                    Text("BL Overlay", color = white, fontSize = 22.sp, fontWeight = FontWeight.Bold)
                                    Text("Показывает отдельную кнопку поверх игры. Нажми её, чтобы открыть панель.", color = muted, fontSize = 12.sp)
                                    Text(if (overlayAllowed) "РАЗРЕШЕНИЕ ВЫДАНО" else "НУЖНО РАЗРЕШЕНИЕ", color = if (overlayAllowed) Color(0xFF9ED9AE) else Color(0xFFE7B56F), fontSize = 10.sp, fontWeight = FontWeight.Bold)
                                    Spacer(Modifier.weight(1f))
                                    OutlinedButton(onClick = onOverlayPermission, modifier = Modifier.fillMaxWidth()) { Text("РАЗРЕШЕНИЕ ПОВЕРХ ОКОН") }
                                    Button(onClick = onStartOverlay, enabled = overlayAllowed, modifier = Modifier.fillMaxWidth().height(44.dp),
                                        colors = ButtonDefaults.buttonColors(containerColor = white, contentColor = bg)) { Text("ЗАПУСТИТЬ") }
                                    OutlinedButton(onClick = onStopOverlay, modifier = Modifier.fillMaxWidth()) { Text("ВЫКЛЮЧИТЬ ОВЕРЛЕЙ") }
                                }
                            }
                            Card(Modifier.weight(1f).fillMaxHeight(), colors = CardDefaults.cardColors(containerColor = card), shape = RoundedCornerShape(20.dp)) {
                                Column(Modifier.fillMaxSize().padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                    Text("ДОПОЛНИТЕЛЬНО", color = muted, fontSize = 10.sp, letterSpacing = 1.sp)
                                    Text("Доступ к уведомлениям", fontSize = 17.sp, fontWeight = FontWeight.Bold)
                                    Text("Необязательное разрешение Android. Сейчас приложение не читает содержимое уведомлений.", color = muted, fontSize = 11.sp)
                                    Text(if (notificationAllowed) "ДОСТУП ВКЛЮЧЁН" else "ДОСТУП ВЫКЛЮЧЕН", color = muted, fontSize = 10.sp)
                                    Spacer(Modifier.weight(1f))
                                    OutlinedButton(onClick = onNotificationSettings, modifier = Modifier.fillMaxWidth()) { Text("НАСТРОИТЬ ДОСТУП") }
                                }
                            }
                        }
                        Text("Если кнопка не появляется, проверь разрешение «Поверх других приложений» для BL-Launcher.", color = muted, fontSize = 9.sp)
                    }
                }
            }
        }
    }
}

@Composable
private fun FeatureCard(title: String, subtitle: String, detail: String) {
    Card(
        Modifier.fillMaxWidth().height(132.dp),
        colors = CardDefaults.cardColors(containerColor = Color(0xFF171A20)),
        shape = RoundedCornerShape(20.dp)
    ) {
        Column(Modifier.fillMaxSize().padding(18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text(title, color = Color(0xFF9AA3AF), fontSize = 9.sp, letterSpacing = 1.sp)
            Text(subtitle, color = Color(0xFFF4F6F8), fontSize = 17.sp, fontWeight = FontWeight.Bold)
            Text(detail, color = Color(0xFF9AA3AF), fontSize = 11.sp)
        }
    }
}
