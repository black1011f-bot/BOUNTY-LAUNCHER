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
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.horizontalScroll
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
            startOverlayService()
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
    val bg = Color(0xFF080A0D)
    val card = Color(0xFF171C23)
    val card2 = Color(0xFF202833)
    val white = Color(0xFFFFFFFF)
    val muted = Color(0xFFD0D7E0)
    val accent = Color(0xFFEAF1FA)
    var page by remember { mutableIntStateOf(0) }

    MaterialTheme(colorScheme = darkColorScheme(
        background = bg, surface = card, primary = accent,
        onPrimary = bg, onBackground = white, onSurface = white,
        secondary = Color(0xFFB8C8DB)
    )) {
        Column(
            Modifier.fillMaxSize().background(bg)
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 16.dp, vertical = 14.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Image(painterResource(R.drawable.ic_launcher), "BOUNTY LAUNCHER", Modifier.size(54.dp))
                Spacer(Modifier.width(12.dp))
                Column(Modifier.weight(1f)) {
                    Text("BOUNTY LAUNCHER", color = white, fontSize = 19.sp, fontWeight = FontWeight.Black)
                    Text("MINECRAFT BEDROCK", color = muted, fontSize = 11.sp, letterSpacing = 1.2.sp)
                }
                Text(if (installed) "ИГРА НАЙДЕНА" else "ИГРА НЕ НАЙДЕНА",
                    color = if (installed) Color(0xFF9FE0B2) else Color(0xFFFFC078),
                    fontSize = 10.sp, fontWeight = FontWeight.Bold,
                    modifier = Modifier.background(card2, RoundedCornerShape(30.dp)).padding(horizontal = 10.dp, vertical = 8.dp))
            }

            Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf("Главная", "Аддоны", "Оверлей").forEachIndexed { index, label ->
                    val selected = page == index
                    TextButton(onClick = { page = index }, modifier = Modifier.background(if (selected) accent else card2, RoundedCornerShape(12.dp))) {
                        Text(label, color = if (selected) bg else white, fontWeight = FontWeight.Bold, fontSize = 13.sp)
                    }
                }
            }

            when (page) {
                0 -> {
                    PanelCard {
                        Text("Игровой центр", color = white, fontSize = 23.sp, fontWeight = FontWeight.Bold)
                        Text("Minecraft Bedrock " + (version ?: "не установлена"), color = muted, fontSize = 14.sp)
                        Text(if (installed) "Игра установлена. Запускай её прямо отсюда." else "Установи Minecraft Bedrock, чтобы пользоваться импортом дополнений.", color = muted, fontSize = 13.sp)
                        Button(onClick = onLaunch, enabled = installed, modifier = Modifier.fillMaxWidth().height(48.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = accent, contentColor = bg, disabledContainerColor = Color(0xFF414B58), disabledContentColor = white)) {
                            Text("ЗАПУСТИТЬ MINECRAFT", fontWeight = FontWeight.Bold)
                        }
                        OutlinedButton(onClick = onInstall, enabled = !installed, modifier = Modifier.fillMaxWidth()) { Text("ОТКРЫТЬ GOOGLE PLAY", color = white) }
                    }
                    PanelCard {
                        Text("BL Overlay", color = white, fontSize = 20.sp, fontWeight = FontWeight.Bold)
                        Text("Плавающая кнопка поверх игры. Нажми «Включить», затем сверни BL и открой Minecraft.", color = muted, fontSize = 13.sp)
                        Button(onClick = onStartOverlay, enabled = overlayAllowed, modifier = Modifier.fillMaxWidth().height(46.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = accent, contentColor = bg, disabledContainerColor = Color(0xFF414B58), disabledContentColor = white)) { Text("ВКЛЮЧИТЬ ОВЕРЛЕЙ") }
                        if (!overlayAllowed) OutlinedButton(onClick = onOverlayPermission, modifier = Modifier.fillMaxWidth()) { Text("ВЫДАТЬ РАЗРЕШЕНИЕ", color = white) }
                    }
                }
                1 -> {
                    PanelCard {
                        Text("Библиотека дополнений", color = white, fontSize = 22.sp, fontWeight = FontWeight.Bold)
                        Text("Аддоны Bedrock скачиваются внутри BL и передаются в Minecraft для импорта. После импорта активируй набор в настройках своего мира.", color = muted, fontSize = 13.sp)
                        Text("HUD / F3 PANEL", color = white, fontSize = 15.sp, fontWeight = FontWeight.Bold)
                        Text("Координаты, биом, направление, скорость, здоровье мобов и мини-карта. Совместимость зависит от версии Minecraft.", color = muted, fontSize = 12.sp)
                        OutlinedButton(onClick = onImport, enabled = installed, modifier = Modifier.fillMaxWidth()) { Text("ИМПОРТИРОВАТЬ ФАЙЛ С УСТРОЙСТВА", color = white) }
                        Text("Встроенная загрузка из каталога ещё подключается. Не буду показывать кнопки, которые ничего не делают.", color = Color(0xFFFFC078), fontSize = 12.sp)
                    }
                }
                else -> {
                    PanelCard {
                        Text("Настройки оверлея", color = white, fontSize = 22.sp, fontWeight = FontWeight.Bold)
                        Text(if (overlayAllowed) "Разрешение «Поверх других приложений» выдано." else "Нужно разрешение Android на показ поверх других приложений.", color = muted, fontSize = 13.sp)
                        OutlinedButton(onClick = onOverlayPermission, modifier = Modifier.fillMaxWidth()) { Text("РАЗРЕШЕНИЕ ПОВЕРХ ОКОН", color = white) }
                        Button(onClick = onStartOverlay, enabled = overlayAllowed, modifier = Modifier.fillMaxWidth().height(46.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = accent, contentColor = bg, disabledContainerColor = Color(0xFF414B58), disabledContentColor = white)) { Text("ЗАПУСТИТЬ ОВЕРЛЕЙ") }
                        OutlinedButton(onClick = onStopOverlay, modifier = Modifier.fillMaxWidth()) { Text("ВЫКЛЮЧИТЬ ОВЕРЛЕЙ", color = Color(0xFFFFA0A0)) }
                    }
                    PanelCard {
                        Text("Уведомления", color = white, fontSize = 17.sp, fontWeight = FontWeight.Bold)
                        Text("Доступ к уведомлениям сейчас не нужен для работы плавающей панели.", color = muted, fontSize = 12.sp)
                        Text(if (notificationAllowed) "Доступ включён" else "Доступ выключен", color = muted, fontSize = 12.sp)
                        OutlinedButton(onClick = onNotificationSettings, modifier = Modifier.fillMaxWidth()) { Text("НАСТРОИТЬ УВЕДОМЛЕНИЯ", color = white) }
                    }
                }
            }
            Text("BL GAMING  •  Версия приложения 1.8", color = Color(0xFFB5C0CD), fontSize = 11.sp)
        }
    }
}

@Composable
private fun PanelCard(content: @Composable ColumnScope.() -> Unit) {
    Card(modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape(18.dp), colors = CardDefaults.cardColors(containerColor = Color(0xFF171C23))) {
        Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(11.dp), content = content)
    }
}
