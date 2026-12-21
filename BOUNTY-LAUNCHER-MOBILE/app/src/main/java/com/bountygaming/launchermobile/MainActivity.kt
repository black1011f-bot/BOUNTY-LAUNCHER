package com.bountygaming.launchermobile

import android.content.ActivityNotFoundException
import android.content.ComponentName
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.horizontalScroll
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
import androidx.core.content.FileProvider
import java.io.ByteArrayOutputStream
import java.io.File
import java.util.UUID
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream

private const val MC_PACKAGE = "com.mojang.minecraftpe"
private const val XBOX_GAMERTAG_URL = "https://social.xbox.com/changegamertag"
private const val PREFS = "bl_launcher"
private data class InstalledGame(val packageName: String, val label: String, val version: String)

class MainActivity : ComponentActivity() {
    private var gameVersion by mutableStateOf<String?>(null)
    private var gameInstalled by mutableStateOf(false)
    private var installedGames by mutableStateOf<List<InstalledGame>>(emptyList())
    private var selectedGamePackage by mutableStateOf<String?>(null)
    private var overlayAllowed by mutableStateOf(false)
    private var notificationAllowed by mutableStateOf(false)
    private var launcherNickname by mutableStateOf("Player")

    private val customSkinPicker = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) makeCustomSkinPack(uri)
    }

    private val addonPicker = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) openUriInMinecraft(uri, "application/octet-stream")
    }

    private val apkPicker = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri -> if (uri != null) installSelectedApk(uri) }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        launcherNickname = getSharedPreferences(PREFS, MODE_PRIVATE).getString("launcher_nickname", "Player") ?: "Player"
        refreshStatus()

        setContent {
            var showIntro by remember { mutableStateOf(true) }
            Box(Modifier.fillMaxSize()) {
                LauncherScreen(
                    nickname = launcherNickname,
                    gameVersion = gameVersion,
                    gameInstalled = gameInstalled,
                    installedGames = installedGames,
                    selectedGamePackage = selectedGamePackage,
                    onSelectGame = { selectedGamePackage = it },
                    onImportApk = { apkPicker.launch(arrayOf("application/vnd.android.package-archive")) },
                    overlayAllowed = overlayAllowed,
                    notificationAllowed = notificationAllowed,
                    onNicknameChange = { launcherNickname = it },
                    onSaveNickname = ::saveLauncherNickname,
                    onOpenGamertag = ::openGamertagSettings,
                    onStartOverlay = ::startOverlay,
                    onStopOverlay = ::stopOverlay,
                    onOverlayPermission = ::requestOverlayPermission,
                    onInstallSkinPack = { installBundledPack("addons/BL-Skin-Collection.mcpack", "BL Skin Collection") },
                    onInstallHdPack = { installBundledPack("addons/BL-HD-Voxel-Textures.mcpack", "BL HD Voxel Textures 512x") },
                    onPickCustomSkin = { customSkinPicker.launch(arrayOf("image/png")) },
                    onPickAddon = { addonPicker.launch(arrayOf("*/*")) }
                )
                if (showIntro) WinterIntro(onFinished = { showIntro = false })
            }
        }
    }

    override fun onResume() {
        super.onResume()
        refreshStatus()
        val prefs = getSharedPreferences(PREFS, MODE_PRIVATE)
        val shouldStart = prefs.getBoolean("overlay_enabled", false) || prefs.getBoolean("overlay_permission_pending", false)
        if (overlayAllowed && shouldStart) {
            prefs.edit().putBoolean("overlay_enabled", true).putBoolean("overlay_permission_pending", false).apply()
            try { startOverlayService() } catch (_: Exception) {
                Toast.makeText(this, "Android не разрешил запустить оверлей. Проверь разрешение BL.", Toast.LENGTH_LONG).show()
            }
        }
    }

    private fun refreshStatus() {
        val found = mutableListOf<InstalledGame>()
        try {
            val query = Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)
            @Suppress("DEPRECATION")
            packageManager.queryIntentActivities(query, 0).forEach { item ->
                val app = item.activityInfo.applicationInfo
                val label = packageManager.getApplicationLabel(app).toString()
                val pkg = app.packageName
                if ((label.contains("minecraft", true) || label.contains("mcpe", true) || label.contains("bedrock", true) || pkg.contains("minecraft", true) || pkg.contains("mcpe", true) || pkg == MC_PACKAGE) && found.none { it.packageName == pkg }) {
                    try { @Suppress("DEPRECATION")
                        val info = packageManager.getPackageInfo(pkg, 0)
                        found.add(InstalledGame(pkg, label, info.versionName ?: "Версия не определена"))
                    } catch (_: Exception) { }
                }
            }
        } catch (_: Exception) { }
        installedGames = found.sortedWith(compareBy<InstalledGame> { it.packageName != MC_PACKAGE }.thenBy { it.label.lowercase() })
        if (installedGames.none { it.packageName == selectedGamePackage }) selectedGamePackage = installedGames.firstOrNull()?.packageName
        val selected = installedGames.firstOrNull { it.packageName == selectedGamePackage }
        gameInstalled = selected != null
        gameVersion = selected?.version
        overlayAllowed = Settings.canDrawOverlays(this)
        notificationAllowed = isNotificationAccessGranted()
    }

    private fun isNotificationAccessGranted(): Boolean {
        val target = ComponentName(this, BLNotificationListener::class.java)
        val active = Settings.Secure.getString(contentResolver, "enabled_notification_listeners") ?: return false
        return active.split(":").any { ComponentName.unflattenFromString(it) == target }
    }

    private fun saveLauncherNickname() {
        val clean = launcherNickname.trim().take(24).ifBlank { "Player" }
        launcherNickname = clean
        getSharedPreferences(PREFS, MODE_PRIVATE).edit().putString("launcher_nickname", clean).apply()
        Toast.makeText(this, "Имя профиля BL сохранено.", Toast.LENGTH_SHORT).show()
    }

    private fun openGamertagSettings() {
        try { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(XBOX_GAMERTAG_URL))) }
        catch (_: ActivityNotFoundException) {
            Toast.makeText(this, "Не удалось открыть настройки Xbox Gamertag.", Toast.LENGTH_LONG).show()
        }
    }

    private fun requestOverlayPermission() {
        if (Settings.canDrawOverlays(this)) {
            startOverlay()
            return
        }
        getSharedPreferences(PREFS, MODE_PRIVATE).edit().putBoolean("overlay_permission_pending", true).apply()
        try {
            startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName")))
        } catch (_: Exception) {
            startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION))
        }
    }

    private fun startOverlayService() {
        val intent = Intent(this, BLOverlayService::class.java)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) startForegroundService(intent) else startService(intent)
    }

    private fun startOverlay() {
        if (!Settings.canDrawOverlays(this)) {
            requestOverlayPermission()
            Toast.makeText(this, "Разреши BL-Launcher показ поверх других приложений.", Toast.LENGTH_LONG).show()
            return
        }
        getSharedPreferences(PREFS, MODE_PRIVATE).edit()
            .putBoolean("overlay_enabled", true).putBoolean("overlay_permission_pending", false).apply()
        try {
            startOverlayService()
            Toast.makeText(this, "BL Overlay запускается. Сверни приложение и открой Minecraft.", Toast.LENGTH_LONG).show()
        } catch (_: Exception) {
            getSharedPreferences(PREFS, MODE_PRIVATE).edit().putBoolean("overlay_enabled", false).apply()
            Toast.makeText(this, "Не удалось запустить оверлей. Проверь разрешение «Поверх других приложений».", Toast.LENGTH_LONG).show()
        }
    }

    private fun stopOverlay() {
        getSharedPreferences(PREFS, MODE_PRIVATE).edit()
            .putBoolean("overlay_enabled", false).putBoolean("overlay_permission_pending", false).apply()
        stopService(Intent(this, BLOverlayService::class.java))
        Toast.makeText(this, "BL Overlay выключен.", Toast.LENGTH_SHORT).show()
    }

    private fun launchMinecraft() {
        val prefs = getSharedPreferences(PREFS, MODE_PRIVATE)
        if (Settings.canDrawOverlays(this) && prefs.getBoolean("overlay_enabled", false)) {
            try { startOverlayService() } catch (_: Exception) {}
        }
        val intent = packageManager.getLaunchIntentForPackage(selectedGamePackage ?: MC_PACKAGE)
        if (intent == null) {
            Toast.makeText(this, "Minecraft Bedrock не найдена. Установи игру и вернись сюда.", Toast.LENGTH_LONG).show()
            return
        }
        try { startActivity(intent) }
        catch (_: ActivityNotFoundException) { Toast.makeText(this, "Не удалось открыть Minecraft.", Toast.LENGTH_LONG).show() }
    }

    private fun installSelectedApk(uri: Uri) {
        try {
            startActivity(Intent(Intent.ACTION_VIEW).apply { setDataAndType(uri, "application/vnd.android.package-archive"); addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION) })
        } catch (_: Exception) { Toast.makeText(this, "Не удалось открыть APK. Проверь разрешение Android на установку из этого источника.", Toast.LENGTH_LONG).show() }
    }

    private fun installBundledPack(assetPath: String, title: String) {
        if (!gameInstalled) {
            Toast.makeText(this, "Сначала установи Minecraft Bedrock.", Toast.LENGTH_LONG).show()
            return
        }
        try {
            val target = File(cacheDir, "packs").apply { mkdirs() }
            val file = File(target, assetPath.substringAfterLast('/'))
            assets.open(assetPath).use { input -> file.outputStream().use { output -> input.copyTo(output) } }
            openFileInMinecraft(file, "application/octet-stream")
            Toast.makeText(this, "$title передан Minecraft для импорта.", Toast.LENGTH_LONG).show()
        } catch (_: Exception) {
            Toast.makeText(this, "Не удалось подготовить пакет. Перезапусти BL-Launcher.", Toast.LENGTH_LONG).show()
        }
    }

    private fun openFileInMinecraft(file: File, mime: String) {
        val uri = FileProvider.getUriForFile(this, "$packageName.fileprovider", file)
        val direct = Intent(Intent.ACTION_VIEW).apply {
            setDataAndType(uri, mime)
            setPackage(MC_PACKAGE)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        try {
            if (direct.resolveActivity(packageManager) != null) startActivity(direct)
            else {
                val chooserIntent = Intent(Intent.ACTION_VIEW).apply {
                    setDataAndType(uri, mime)
                    addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                }
                startActivity(Intent.createChooser(chooserIntent, "Импортировать в Minecraft"))
            }
        } catch (_: Exception) {
            Toast.makeText(this, "Не удалось передать файл Minecraft. Убедись, что игра установлена.", Toast.LENGTH_LONG).show()
        }
    }

    private fun openUriInMinecraft(uri: Uri, mime: String) {
        val direct = Intent(Intent.ACTION_VIEW).apply {
            setDataAndType(uri, mime)
            setPackage(MC_PACKAGE)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        try {
            if (direct.resolveActivity(packageManager) != null) startActivity(direct)
            else {
                val chooserIntent = Intent(Intent.ACTION_VIEW).apply {
                    setDataAndType(uri, mime)
                    addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                }
                startActivity(Intent.createChooser(chooserIntent, "Открыть файл через Minecraft"))
            }
        } catch (_: Exception) {
            Toast.makeText(this, "Minecraft не смогла открыть файл. Выбери .mcpack или .mcaddon.", Toast.LENGTH_LONG).show()
        }
    }

    private fun makeCustomSkinPack(uri: Uri) {
        if (!gameInstalled) {
            Toast.makeText(this, "Сначала установи Minecraft Bedrock.", Toast.LENGTH_LONG).show()
            return
        }
        try {
            val bitmap = contentResolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it) }
            if (bitmap == null || bitmap.width != 64 || bitmap.height != 64) {
                Toast.makeText(this, "Нужен PNG-скин Minecraft размером 64×64.", Toast.LENGTH_LONG).show()
                return
            }
            val png = ByteArrayOutputStream().use { out -> bitmap.compress(Bitmap.CompressFormat.PNG, 100, out); out.toByteArray() }
            val headerId = UUID.randomUUID().toString()
            val moduleId = UUID.randomUUID().toString()
            val manifest = """{"format_version":2,"header":{"name":"BL Custom Skin","description":"Skin imported with BL-Launcher","uuid":"$headerId","version":[1,0,0]},"modules":[{"type":"skin_pack","uuid":"$moduleId","version":[1,0,0]}]}"""
            val skins = """{"serialize_name":"bl_custom_skin","localization_name":"bl_custom_skin","skins":[{"localization_name":"user_skin","geometry":"geometry.humanoid.custom","texture":"skin.png","type":"free"}]}"""
            val outDir = File(cacheDir, "packs").apply { mkdirs() }
            val packFile = File(outDir, "BL-Custom-Skin.mcpack")
            ZipOutputStream(packFile.outputStream()).use { zip ->
                zip.putNextEntry(ZipEntry("manifest.json")); zip.write(manifest.toByteArray()); zip.closeEntry()
                zip.putNextEntry(ZipEntry("skins.json")); zip.write(skins.toByteArray()); zip.closeEntry()
                zip.putNextEntry(ZipEntry("skin.png")); zip.write(png); zip.closeEntry()
                zip.putNextEntry(ZipEntry("texts/en_US.lang"))
                zip.write("skinpack.bl_custom_skin=BL Custom Skin\nskin.bl_custom_skin.user_skin=Импортированный скин\n".toByteArray())
                zip.closeEntry()
                zip.putNextEntry(ZipEntry("texts/languages.json")); zip.write("[\"en_US\"]".toByteArray()); zip.closeEntry()
            }
            openFileInMinecraft(packFile, "application/octet-stream")
            Toast.makeText(this, "Твой скин упакован и передан Minecraft. Выбери его в Dressing Room → Classic Skins.", Toast.LENGTH_LONG).show()
        } catch (_: Exception) {
            Toast.makeText(this, "Не удалось создать скин-пак. Проверь PNG-файл.", Toast.LENGTH_LONG).show()
        }
    }
}

@Composable
private fun LauncherScreen(
    nickname: String,
    gameVersion: String?,
    gameInstalled: Boolean,
    installedGames: List<InstalledGame>,
    selectedGamePackage: String?,
    onSelectGame: (String) -> Unit,
    onImportApk: () -> Unit,
    overlayAllowed: Boolean,
    notificationAllowed: Boolean,
    onNicknameChange: (String) -> Unit,
    onSaveNickname: () -> Unit,
    onLaunchGame: () -> Unit,
    onOpenGamertag: () -> Unit,
    onStartOverlay: () -> Unit,
    onStopOverlay: () -> Unit,
    onOverlayPermission: () -> Unit,
    onInstallSkinPack: () -> Unit,
    onInstallHdPack: () -> Unit,
    onPickCustomSkin: () -> Unit,
    onPickAddon: () -> Unit
) {
    val bg = Color(0xFF080A0D)
    val surface = Color(0xFF171D25)
    val surface2 = Color(0xFF252F3B)
    val white = Color(0xFFFFFFFF)
    val muted = Color(0xFFD1D9E2)
    val accent = Color(0xFFF0F4F8)
    var page by remember { mutableIntStateOf(0) }

    MaterialTheme(colorScheme = darkColorScheme(
        background = bg, surface = surface, primary = accent,
        onPrimary = bg, onBackground = white, onSurface = white,
        secondary = Color(0xFFB7C7DA)
    )) {
        Column(
            Modifier.fillMaxSize().background(bg).verticalScroll(rememberScrollState())
                .padding(start = 16.dp, end = 16.dp, top = 14.dp, bottom = 22.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Image(painterResource(R.drawable.bounty_launcher_user), "BOUNTY LAUNCHER", Modifier.size(58.dp))
                Spacer(Modifier.width(12.dp))
                Column(Modifier.weight(1f)) {
                    Text("BOUNTY LAUNCHER", color = white, fontSize = 19.sp, fontWeight = FontWeight.Black)
                    Text("MINECRAFT BEDROCK", color = muted, fontSize = 10.sp, letterSpacing = 1.3.sp)
                }
                Text(
                    if (gameInstalled) "ИГРА НАЙДЕНА" else "НЕТ ИГРЫ",
                    color = if (gameInstalled) Color(0xFF9FE0B2) else Color(0xFFFFC078),
                    fontSize = 9.sp, fontWeight = FontWeight.Bold,
                    modifier = Modifier.background(surface2, RoundedCornerShape(30.dp)).padding(horizontal = 10.dp, vertical = 8.dp)
                )
            }

            Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf("Главная", "Аддоны", "Скины", "Оверлей").forEachIndexed { index, label ->
                    val selected = page == index
                    Button(
                        onClick = { page = index },
                        contentPadding = PaddingValues(horizontal = 17.dp, vertical = 9.dp),
                        colors = ButtonDefaults.buttonColors(
                            containerColor = if (selected) accent else surface2,
                            contentColor = if (selected) bg else white
                        )
                    ) { Text(label, fontWeight = FontWeight.Bold, fontSize = 13.sp) }
                }
            }

            when (page) {
                0 -> {
                    PanelCard(surface) {
                        Text("Привет, $nickname", color = white, fontSize = 23.sp, fontWeight = FontWeight.Bold)
                        Text("Minecraft Bedrock • ${installedGames.size} найдено", color = muted, fontSize = 14.sp)
                        if (installedGames.isEmpty()) Text("Сборки не найдены. Можно выбрать APK на телефоне и установить его через системное окно Android.", color = muted, fontSize = 13.sp)
                        installedGames.forEach { game ->
                            val active = selectedGamePackage == game.packageName
                            OutlinedButton(onClick = { onSelectGame(game.packageName) }, modifier = Modifier.fillMaxWidth(), colors = ButtonDefaults.outlinedButtonColors(containerColor = if (active) surface2 else surface, contentColor = white), border = androidx.compose.foundation.BorderStroke(if (active) 2.dp else 1.dp, if (active) white else muted)) {
                                Column(Modifier.fillMaxWidth()) { Text((if (active) "●  " else "○  ") + game.label, fontWeight = FontWeight.Bold); Text(game.version + " • " + game.packageName, color = muted, fontSize = 10.sp) }
                            }
                        }
                        Button(onClick = onLaunchGame, enabled = gameInstalled, modifier = Modifier.fillMaxWidth().height(48.dp), colors = ButtonDefaults.buttonColors(containerColor = accent, contentColor = bg, disabledContainerColor = surface2, disabledContentColor = muted)) { Text("ЗАПУСТИТЬ ВЫБРАННУЮ СБОРКУ", fontWeight = FontWeight.Bold) }
                        OutlinedButton(onClick = onImportApk, modifier = Modifier.fillMaxWidth()) { Text("ВЫБРАТЬ APK С ТЕЛЕФОНА", color = white) }
                    }
                    PanelCard(surface) {
                        Text("Профиль BL", color = white, fontSize = 19.sp, fontWeight = FontWeight.Bold)
                        Text("Имя профиля внутри лаунчера", color = muted, fontSize = 12.sp)
                        OutlinedTextField(
                            value = nickname,
                            onValueChange = { onNicknameChange(it.take(24)) },
                            modifier = Modifier.fillMaxWidth(),
                            singleLine = true,
                            label = { Text("Имя в BL-Launcher") },
                            colors = OutlinedTextFieldDefaults.colors(
                                focusedTextColor = white, unfocusedTextColor = white,
                                focusedContainerColor = surface2, unfocusedContainerColor = surface2,
                                focusedBorderColor = accent, unfocusedBorderColor = Color(0xFF667384),
                                focusedLabelColor = accent, unfocusedLabelColor = muted,
                                cursorColor = accent
                            )
                        )
                        Button(onClick = onSaveNickname, modifier = Modifier.fillMaxWidth(), colors = ButtonDefaults.buttonColors(containerColor = accent, contentColor = bg)) {
                            Text("СОХРАНИТЬ ИМЯ", fontWeight = FontWeight.Bold)
                        }
                        Text("Ник, который видят другие игроки, — это Xbox Gamertag Microsoft, а не имя профиля BL.", color = muted, fontSize = 12.sp)
                        OutlinedButton(onClick = onOpenGamertag, modifier = Modifier.fillMaxWidth()) {
                            Text("ИЗМЕНИТЬ XBOX GAMERTAG", color = white)
                        }
                    }
                }
                1 -> {
                    PanelCard(surface) {
                        Text("BL HD Voxel Textures 512x", color = white, fontSize = 20.sp, fontWeight = FontWeight.Bold)
                        Text("Офлайн-пак: 107 оригинальных текстур блоков в разрешении 512×512. Размер файла около 46 МБ. После импорта включи его в настройках ресурсов мира.", color = muted, fontSize = 13.sp)
                        Text("Внимание: 512x — тяжёлый пак. На Galaxy A16 он может снизить FPS. Не включай его, если важнее плавность.", color = Color(0xFFFFC078), fontSize = 12.sp, fontWeight = FontWeight.Medium)
                        Button(onClick = onInstallHdPack, enabled = gameInstalled, modifier = Modifier.fillMaxWidth().height(48.dp), colors = ButtonDefaults.buttonColors(containerColor = accent, contentColor = bg)) {
                            Text("ИМПОРТИРОВАТЬ HD-ПАК В MINECRAFT", fontWeight = FontWeight.Bold)
                        }
                    }
                    PanelCard(surface) {
                        Text("Собственные аддоны", color = white, fontSize = 18.sp, fontWeight = FontWeight.Bold)
                        Text("Открыть .mcpack или .mcaddon с телефона и передать его Minecraft для импорта.", color = muted, fontSize = 13.sp)
                        OutlinedButton(onClick = onPickAddon, enabled = gameInstalled, modifier = Modifier.fillMaxWidth()) { Text("ВЫБРАТЬ АДДОН", color = white) }
                    }
                }
                2 -> {
                    PanelCard(surface) {
                        Text("BL Skin Collection", color = white, fontSize = 21.sp, fontWeight = FontWeight.Bold)
                        Text("16 оригинальных скинов BL: Frost Runner, Obsidian Guard, Forest Ranger, Desert Nomad, Neon Pilot и другие.", color = muted, fontSize = 13.sp)
                        Button(onClick = onInstallSkinPack, enabled = gameInstalled, modifier = Modifier.fillMaxWidth().height(48.dp), colors = ButtonDefaults.buttonColors(containerColor = accent, contentColor = bg)) {
                            Text("УСТАНОВИТЬ 16 СКИНОВ", fontWeight = FontWeight.Bold)
                        }
                        Text("После импорта: Dressing Room → Classic Skins → BL Skin Collection → выбери скин → Equip.", color = muted, fontSize = 12.sp)
                    }
                    PanelCard(surface) {
                        Text("Свой скин", color = white, fontSize = 19.sp, fontWeight = FontWeight.Bold)
                        Text("Выбери PNG-скин Minecraft 64×64. BL упакует его в .mcpack и передаст игре.", color = muted, fontSize = 13.sp)
                        OutlinedButton(onClick = onPickCustomSkin, enabled = gameInstalled, modifier = Modifier.fillMaxWidth()) { Text("ВЫБРАТЬ PNG-СКИН", color = white) }
                    }
                    PanelCard(surface) {
                        Text("Игровой ник", color = white, fontSize = 18.sp, fontWeight = FontWeight.Bold)
                        Text("Для сетевой игры используется Xbox Gamertag. Его можно изменить через Microsoft/Xbox; локальное имя BL не подменяет сетевой ник.", color = muted, fontSize = 12.sp)
                        OutlinedButton(onClick = onOpenGamertag, modifier = Modifier.fillMaxWidth()) { Text("ОТКРЫТЬ НАСТРОЙКИ GAMERTAG", color = white) }
                    }
                }
                else -> {
                    PanelCard(surface) {
                        Image(painterResource(R.drawable.bl_overlay_user), "BL Overlay", Modifier.size(48.dp))
                        Text("BL Overlay", color = white, fontSize = 21.sp, fontWeight = FontWeight.Bold)
                        Text("Плавающая иконка появляется поверх Minecraft. Нажми её, чтобы открыть компактную панель.", color = muted, fontSize = 13.sp)
                        Text(if (overlayAllowed) "РАЗРЕШЕНИЕ ВЫДАНО" else "НУЖНО РАЗРЕШЕНИЕ ANDROID", color = if (overlayAllowed) Color(0xFF9FE0B2) else Color(0xFFFFC078), fontSize = 11.sp, fontWeight = FontWeight.Bold)
                        if (!overlayAllowed) OutlinedButton(onClick = onOverlayPermission, modifier = Modifier.fillMaxWidth()) {
                            Text("РАЗРЕШИТЬ ПОКАЗ ПОВЕРХ ОКОН", color = white)
                        }
                        Button(onClick = onStartOverlay, enabled = overlayAllowed, modifier = Modifier.fillMaxWidth().height(46.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = accent, contentColor = bg, disabledContainerColor = surface2, disabledContentColor = muted)) {
                            Text("ЗАПУСТИТЬ ОВЕРЛЕЙ", fontWeight = FontWeight.Bold)
                        }
                        OutlinedButton(onClick = onStopOverlay, modifier = Modifier.fillMaxWidth()) { Text("ВЫКЛЮЧИТЬ ОВЕРЛЕЙ", color = Color(0xFFFFA0A0)) }
                    }
                    PanelCard(surface) {
                        Text("Что реально умеет оверлей", color = white, fontSize = 17.sp, fontWeight = FontWeight.Bold)
                        Text("Компактная кнопка, перемещение по экрану, быстрый экранный прицел и выключение. Внутренние координаты, здоровье и инвентарь Minecraft не читаются без отдельной интеграции с игрой.", color = muted, fontSize = 12.sp)
                        Text(if (notificationAllowed) "Доступ к уведомлениям включён (не нужен для оверлея)." else "Доступ к уведомлениям выключен (для оверлея не требуется).", color = muted, fontSize = 11.sp)
                    }
                }
            }
            Text("BL GAMING  •  BL-Launcher 2.2", color = Color(0xFFB9C4D0), fontSize = 11.sp)
        }
    }
}

@Composable
private fun PanelCard(color: Color, content: @Composable ColumnScope.() -> Unit) {
    Card(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(19.dp),
        colors = CardDefaults.cardColors(containerColor = color)
    ) {
        Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(11.dp), content = content)
    }
}
