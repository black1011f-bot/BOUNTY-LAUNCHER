#!/usr/bin/env python3
from pathlib import Path
import shutil
import zipfile
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
CUSTOM = ROOT / "BL-CLIENT-ANDROID"

def once(src: str, old: str, new: str, label: str, count: int = 1) -> str:
    found = src.count(old)
    if found != count:
        raise SystemExit(f"{label}: expected {count} match(es), found {found}")
    return src.replace(old, new, count)

def add_import(src: str, line: str) -> str:
    if line not in src:
        src = src.replace("\n\n", "\n" + line + "\n\n", 1)
    return src

def read(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"Required source is missing: {path}")
    return path.read_text(encoding="utf-8")

def write(path: Path, src: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(src, encoding="utf-8")

# 1) Install the supplied BOUNTY backgrounds into Android resources/assets.
archive = CUSTOM / "assets/bounty-backgrounds.zip"
if not archive.is_file():
    raise SystemExit("Bounty background archive was not committed to BL-CLIENT-ANDROID/assets.")
temp = ROOT / ".bounty-backgrounds-stage"
if temp.exists():
    shutil.rmtree(temp)
temp.mkdir(parents=True)
with zipfile.ZipFile(archive) as zf:
    zf.extractall(temp)

drawable = APP / "src/main/res/drawable-nodpi"
drawable.mkdir(parents=True, exist_ok=True)
for name in (
    "bg_fps.webp", "bg_accounts.webp", "bg_mods.webp",
    "bg_settings.webp", "bg_crosshair.webp", "bg_download.webp",
    "bl_game_entry.webp"
):
    source = temp / name
    if not source.is_file() or source.stat().st_size < 1000:
        raise SystemExit(f"Background asset is missing or empty: {name}")
    shutil.copy2(source, drawable / name)

video_dir = APP / "src/main/assets/bounty-backgrounds"
video_dir.mkdir(parents=True, exist_ok=True)
for name in ("bl_home_loop.mp4", "bl_game_loading.mp4"):
    source = temp / name
    if not source.is_file() or source.stat().st_size < 10000:
        raise SystemExit(f"Background video is missing or empty: {name}")
    shutil.copy2(source, video_dir / name)
shutil.rmtree(temp, ignore_errors=True)

# 2) Main page: loop the bundled video while the home screen is visible.
home = JAVA / "ui/screens/BLHomeScene.kt"
s = read(home)
for imp in (
    "import com.israadev.nuxlauncher.ui.components.HomeVideoLayer",
    "import kotlinx.coroutines.Dispatchers",
    "import kotlinx.coroutines.withContext",
    "import java.io.File"
):
    s = add_import(s, imp)
anchor = '    val context = LocalContext.current\n'
block = '''    val context = LocalContext.current
    val homeVideoFile = remember(context) { File(context.filesDir, "bounty-backgrounds/bl_home_loop.mp4") }
    var homeVideoReady by remember { mutableStateOf(false) }
    LaunchedEffect(homeVideoFile) {
        homeVideoReady = withContext(Dispatchers.IO) {
            runCatching {
                homeVideoFile.parentFile?.mkdirs()
                if (!homeVideoFile.isFile || homeVideoFile.length() < 10000L) {
                    context.assets.open("bounty-backgrounds/bl_home_loop.mp4").use { input ->
                        homeVideoFile.outputStream().use { output -> input.copyTo(output) }
                    }
                }
                homeVideoFile.isFile && homeVideoFile.length() >= 10000L
            }.getOrDefault(false)
        }
    }
'''
s = once(s, anchor, block, "home video setup")
old = '''        Image(
            painter = painterResource(com.israadev.nuxlauncher.R.drawable.bl_home_background),
            contentDescription = "Фон BOUNTY CLIENT",
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize()
        )'''
new = '''        if (homeVideoReady) {
            HomeVideoLayer(
                file = homeVideoFile,
                volume = 0f,
                playing = true,
                ambient = null,
                onFrameReady = {},
                onFailed = { homeVideoReady = false },
                modifier = Modifier.fillMaxSize()
            )
        } else {
            Image(
                painter = painterResource(com.israadev.nuxlauncher.R.drawable.bl_home_background),
                contentDescription = "Фон BOUNTY CLIENT",
                contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxSize()
            )
        }'''
s = once(s, old, new, "home video surface")
write(home, s)

# 3) Game launch/loading: use the supplied loop video and transparent BOUNTY logo.
loading = JAVA / "ui/components/GameLoadingOverlay.kt"
s = read(loading)
for imp in (
    "import androidx.compose.ui.res.painterResource",
    "import androidx.compose.foundation.layout.heightIn",
    "import com.israadev.nuxlauncher.R"
):
    s = add_import(s, imp)
anchor = '    val context = LocalContext.current\n'
block = '''    val context = LocalContext.current
    val launchVideoFile = remember(context) { File(context.filesDir, "bounty-backgrounds/bl_game_loading.mp4") }
    var launchVideoReady by remember(visible) { mutableStateOf(false) }
    LaunchedEffect(visible, launchVideoFile) {
        if (visible) {
            launchVideoReady = withContext(Dispatchers.IO) {
                runCatching {
                    launchVideoFile.parentFile?.mkdirs()
                    if (!launchVideoFile.isFile || launchVideoFile.length() < 10000L) {
                        context.assets.open("bounty-backgrounds/bl_game_loading.mp4").use { input ->
                            launchVideoFile.outputStream().use { output -> input.copyTo(output) }
                        }
                    }
                    launchVideoFile.isFile && launchVideoFile.length() >= 10000L
                }.getOrDefault(false)
            }
        }
    }
'''
s = once(s, anchor, block, "launch video setup")
old = '''        panorama.value?.let { image ->
            Image(
                bitmap = image,
                contentDescription = null,
                contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxSize()
            )
        }'''
new = '''        if (launchVideoReady) {
            HomeVideoLayer(
                file = launchVideoFile,
                volume = 0f,
                playing = visible,
                ambient = null,
                onFrameReady = {},
                onFailed = { launchVideoReady = false },
                modifier = Modifier.fillMaxSize()
            )
        } else {
            panorama.value?.let { image ->
                Image(
                    bitmap = image,
                    contentDescription = null,
                    contentScale = ContentScale.Crop,
                    modifier = Modifier.fillMaxSize()
                )
            }
        }'''
s = once(s, old, new, "loading video surface")
anchor = '''        Column(
            modifier = Modifier
                .align(Alignment.Center)
                .widthIn(max = 660.dp)'''
logo = '''        Image(
            painter = painterResource(R.drawable.bl_game_entry),
            contentDescription = "BOUNTY CLIENT",
            contentScale = ContentScale.Fit,
            modifier = Modifier
                .align(Alignment.TopCenter)
                .padding(top = edge * 1.35f)
                .fillMaxWidth(0.72f)
                .heightIn(max = 128.dp)
        )
        Column(
            modifier = Modifier
                .align(Alignment.Center)
                .widthIn(max = 660.dp)'''
s = once(s, anchor, logo, "loading screen logo")
write(loading, s)

# 4) The Minecraft download window uses the supplied room background, cropped to fill.
download = JAVA / "ui/dialogs/NuxDownloadProgressDialog.kt"
s = read(download)
for imp in (
    "import androidx.compose.foundation.Image",
    "import androidx.compose.ui.layout.ContentScale",
    "import androidx.compose.ui.res.painterResource",
    "import com.israadev.nuxlauncher.R"
):
    s = add_import(s, imp)
old = '''        Box(Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.80f)), contentAlignment = Alignment.Center) {
            Surface('''
new = '''        Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
            Image(
                painter = painterResource(R.drawable.bg_download),
                contentDescription = null,
                contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxSize()
            )
            Box(Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.66f)))
            Surface('''
s = once(s, old, new, "download dialog background")
write(download, s)

# 5) Section backdrops: they cover the display without stretching and keep text readable.
dashboard = JAVA / "ui/screens/DashboardScreen.kt"
s = read(dashboard)
for imp in (
    "import androidx.compose.ui.res.painterResource",
    "import com.israadev.nuxlauncher.R"
):
    s = add_import(s, imp)
anchor = '''            if (currentTab != "home") {
                Box(
                    modifier = Modifier
                        .fillMaxSize()
                        .background(scrim)
                )
            }'''
insert = '''            val bountySectionBackground = when (currentTab) {
                "fps", "graphics" -> R.drawable.bg_fps
                "accounts" -> R.drawable.bg_accounts
                "mods", "instance_content" -> R.drawable.bg_mods
                "settings", "recording_stream" -> R.drawable.bg_settings
                "crosshair" -> R.drawable.bg_crosshair
                else -> 0
            }
            if (currentTab != "home" && bountySectionBackground != 0) {
                Image(
                    painter = painterResource(bountySectionBackground),
                    contentDescription = null,
                    contentScale = ContentScale.Crop,
                    modifier = Modifier.fillMaxSize()
                )
                Box(
                    Modifier.fillMaxSize().background(
                        Brush.verticalGradient(
                            listOf(
                                Color.Black.copy(alpha = 0.20f),
                                Color.Black.copy(alpha = 0.14f),
                                Color.Black.copy(alpha = 0.30f)
                            )
                        )
                    )
                )
            }
            if (currentTab != "home") {
                Box(
                    modifier = Modifier
                        .fillMaxSize()
                        .background(scrim)
                )
            }'''
s = once(s, anchor, insert, "section backgrounds layer")

# Move recording/streamer settings into a separate menu route.
anchor = '''                            "accounts" -> AccountsScreen(
                                onNavigateBack = { currentTab = "home" },
                                onOpenMods = openMods,
                                onOpenSettings = { currentTab = "settings" },
                                modifier = Modifier.fillMaxSize()
                            )
                            else -> SettingsScreen('''
route = '''                            "accounts" -> AccountsScreen(
                                onNavigateBack = { currentTab = "home" },
                                onOpenMods = openMods,
                                onOpenSettings = { currentTab = "settings" },
                                modifier = Modifier.fillMaxSize()
                            )
                            "recording_stream" -> SettingsScreen(
                                onNavigateBack = { currentTab = "home" },
                                onOpenMods = openMods,
                                onOpenAccounts = { currentTab = "accounts" },
                                onOpenGuiEditor = { currentTab = "gui_editor" },
                                onChangeBackground = { showBgDialog = true },
                                embedded = true,
                                compactNav = true,
                                recordingStandalone = true,
                                modifier = Modifier.fillMaxSize()
                            )
                            else -> SettingsScreen('''
s = once(s, anchor, route, "standalone recording route")
write(dashboard, s)

# 6) Settings: remove the old Game/Graphics/Advanced categories; expose recording separately.
settings = JAVA / "ui/screens/SettingsScreen.kt"
s = read(settings)
s = once(
    s,
    '    compactNav: Boolean = false,\n    modifier: Modifier = Modifier',
    '    compactNav: Boolean = false,\n    recordingStandalone: Boolean = false,\n    modifier: Modifier = Modifier',
    "standalone recording parameter"
)
s = once(
    s,
    '    var section by remember { mutableIntStateOf(0) }',
    '    var section by remember(recordingStandalone) { mutableIntStateOf(if (recordingStandalone) 5 else 1) }',
    "settings default category"
)
old = '''    val categories = listOf(
        Triple(0, "Game", Icons.Outlined.ViewInAr),
        Triple(4, "Rust", Icons.Outlined.Memory),
        Triple(1, "Kontrol", Icons.Outlined.SportsEsports),
        Triple(2, "Tampilan", Icons.Outlined.Image),
        Triple(3, "Tentang", Icons.Outlined.Info)
    )'''
new = '''    val categories = if (recordingStandalone) {
        listOf(Triple(5, Tr.t("Rekam & Streamer"), Icons.Outlined.Videocam))
    } else {
        listOf(
            Triple(1, Tr.t("Kontrol"), Icons.Outlined.SportsEsports),
            Triple(2, Tr.t("Tampilan"), Icons.Outlined.Image),
            Triple(4, Tr.t("Engine"), Icons.Outlined.Memory),
            Triple(3, Tr.t("Pembaruan"), Icons.Outlined.SystemUpdate)
        )
    }'''
s = once(s, old, new, "settings categories")
s = once(s, 'SettingsPage("Game › Performa", searching || (section == 0 && gameTab == 0)) {', 'SettingsPage("Game › Performa", false) {', "hide game performance page")
s = once(s, 'SettingsPage("Game › Grafis", searching || (section == 0 && gameTab == 1)) {', 'SettingsPage("Game › Grafis", false) {', "hide settings graphics page")
s = once(s, 'SettingsPage("Game › Rekam & Streamer", searching || (section == 0 && gameTab == 2)) {', 'SettingsPage(Tr.t("Rekam & Streamer"), recordingStandalone && (searching || section == 5)) {', "move recording page")
s = once(s, 'SettingsPage("Game › Lanjutan", searching || (section == 0 && gameTab == 3)) {', 'SettingsPage("Game › Lanjutan", false) {', "hide advanced page")
s = once(s, 'if (searching || section == 4) {', 'if (!recordingStandalone && (searching || section == 4)) {', "hide rust category while in recording screen")
s = once(s, 'SettingsPage("Tentang", searching || section == 3) {', 'SettingsPage(Tr.t("Pembaruan"), !recordingStandalone && (searching || section == 3)) {', "rename client page")
write(settings, s)

# 7) Make the old per-row stagger disappear. The full glass panel still fades in smoothly.
chrome = JAVA / "ui/screens/BLLauncherChrome.kt"
s = read(chrome)
s = once(
    s,
    '    BLQuickNavItem("Настройки", "settings", Icons.Outlined.Settings),\n    BLQuickNavItem("О клиенте", "about", Icons.Outlined.Info)',
    '    BLQuickNavItem("Запись и стрим", "recording_stream", Icons.Outlined.Videocam),\n    BLQuickNavItem("Настройки", "settings", Icons.Outlined.Settings),\n    BLQuickNavItem("О клиенте", "about", Icons.Outlined.Info)',
    "add standalone recording menu item"
)
s = once(s, '                        visibleItems.forEachIndexed { index, item ->', '                        visibleItems.forEach { item ->', "remove indexed navigation animation")
s = once(s, '                                delayMillis = index * 24,\n', '', "remove menu stagger delay")
pattern = re.compile(r'@Composable\nprivate fun BLQuickNavRow\(.*?(?=\n@Composable|\Z)', re.S)
replacement = '''@Composable
private fun BLQuickNavRow(
    item: BLQuickNavItem,
    selected: Boolean,
    onClick: () -> Unit
) {
    val shape = RoundedCornerShape(11.dp)
    Surface(
        modifier = Modifier
            .fillMaxWidth()
            .clip(shape)
            .clickable(onClick = onClick),
        shape = shape,
        color = if (selected) Color.White.copy(alpha = 0.12f) else Color.White.copy(alpha = 0.035f),
        border = androidx.compose.foundation.BorderStroke(
            1.dp,
            if (selected) Color.White.copy(alpha = 0.22f) else Color.Transparent
        )
    ) {
        Row(
            Modifier.fillMaxWidth().padding(horizontal = 10.dp, vertical = 9.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Icon(
                imageVector = item.icon,
                contentDescription = null,
                tint = if (selected) Color.White else BLNavMuted,
                modifier = Modifier.size(18.dp)
            )
            Text(
                text = item.label,
                color = if (selected) Color.White else BLNavWhite.copy(alpha = 0.88f),
                fontSize = 11.sp,
                fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )
        }
    }
}
'''
m = pattern.search(s)
if not m:
    raise SystemExit("Navigation row function not found")
s = s[:m.start()] + replacement + s[m.end():]
s = s.replace('private val BLNavBlack = Color(0xCF0A0C10)', 'private val BLNavBlack = Color(0xB20A0C10)', 1)
write(chrome, s)

# 8) Ensure FPS and crosshair page cards reveal their full-screen background instead of painting opaque black.
fps = JAVA / "ui/screens/BLFpsSettingsScreen.kt"
if fps.is_file():
    s = read(fps)
    s = s.replace('.background(Color(0xFF080A0D))', '.background(Color(0x66080A0D))', 1)
    write(fps, s)

crosshair = JAVA / "ui/screens/BLCrosshairSettingsScreen.kt"
if crosshair.is_file():
    s = read(crosshair)
    s = s.replace('.background(Color.Black)', '.background(Color.Black.copy(alpha = 0.48f))', 1)
    write(crosshair, s)

# 9) Keep the automatic 6 GB class profile light enough for mid-range mobile GPUs.
graphics = JAVA / "core/settings/BLGraphicsPrefs.kt"
if graphics.is_file():
    s = read(graphics)
    old = '''                totalRamMb < 7000 -> BLGraphicsConfig(
                    preset = "auto", renderDistance = 6, simulationDistance = 5, fpsLimit = 60,
                    graphicsPreset = "fast", clouds = "fast", particles = 1,
                    smoothLighting = true, entityShadows = false,
                    mipmapLevels = 2, entityDistancePercent = 90,
                    biomeBlendRadius = 1, vsync = false
                )'''
    new = '''                totalRamMb < 7000 -> BLGraphicsConfig(
                    preset = "auto", renderDistance = 5, simulationDistance = 5, fpsLimit = 60,
                    graphicsPreset = "fast", clouds = "off", particles = 2,
                    smoothLighting = false, entityShadows = false,
                    mipmapLevels = 0, entityDistancePercent = 70,
                    biomeBlendRadius = 0, vsync = false
                )'''
    s = once(s, old, new, "6 GB mobile auto profile")
    write(graphics, s)

# 10) Translate updater copy and status to Russian; use neutral monochrome controls.
update_ui = JAVA / "ui/components/UpdateSettingsSection.kt"
if update_ui.is_file():
    s = read(update_ui)
    replacements = {
        '"Versi klien"':'"Версия клиента"',
        '"Pembaruan"':'"Обновление"',
        '"Memeriksa..."':'"Проверяем..."',
        '"Lihat pembaruan"':'"Посмотреть обновление"',
        '"Buka"':'"Открыть"',
        '"Periksa pembaruan"':'"Проверить обновления"',
        '"Belum diperiksa. Ketuk Periksa pembaruan."':'"Обновление ещё не проверялось. Нажми «Проверить обновления»."',
        '"Memeriksa pembaruan..."':'"Проверяем наличие новой версии..."',
        '"Sudah versi terbaru. Diperiksa pukul ${clock(state.checkedAt)}."':'"Установлена последняя версия. Проверено в " + clock(state.checkedAt) + "."',
        '"Versi ${state.tag.removePrefix("v")} sudah terbit, tetapi APK untuk HP ini ($bits) belum tersedia. Coba lagi nanti."':'"Версия " + state.tag.removePrefix("v") + " уже опубликована, но APK для этого устройства (" + bits + ") пока недоступен."',
        '"Pemeriksaan pembaruan gagal."':'"Не удалось проверить обновления."',
        '"Versi ${state.update.versionName} tersedia."':'"Доступна версия " + state.update.versionName + "."',
        '"Mengunduh versi ${state.update.versionName}... ${percent}%"':'"Скачиваем версию " + state.update.versionName + "... " + percent + "%"',
        '"Versi ${state.update.versionName} siap dipasang."':'"Версия " + state.update.versionName + " готова к установке."',
        '"Butuh izin memasang aplikasi dari Android."':'"Разреши установку обновлений в настройках Android."',
        '"Menunggu konfirmasi pemasangan dari Android..."':'"Ожидаем подтверждение установки Android..."',
        '"Tindakan pembaruan gagal."':'"Не удалось выполнить обновление."'
    }
    for old, new in replacements.items():
        s = s.replace(old, new)
    s = s.replace('backgroundColor = AmberUi.Accent,', 'backgroundColor = Color(0xFF252B33),')
    s = s.replace('borderColor = AmberUi.AccentEdge,', 'borderColor = Color.White.copy(alpha = 0.28f),')
    write(update_ui, s)

# 11) Correct user-facing updater errors.
installer = JAVA / "core/update/UpdateInstaller.kt"
if installer.is_file():
    s = read(installer)
    s = s.replace("Berkas ini bukan APK AmberLauncher.", "Этот файл не является APK BOUNTY CLIENT.")
    s = s.replace(
        "Tanda tangan APK berbeda dari aplikasi yang terpasang, jadi Android akan menolak pembaruan ini.",
        "Подпись APK отличается от установленного клиента. Android не сможет установить это обновление."
    )
    s = s.replace(
        "Berkas pembaruan tidak bisa dibaca sebagai APK. Ketuk Coba lagi untuk mengunduh ulang.",
        "Не удалось прочитать APK обновления. Нажми «Повторить», чтобы скачать его заново."
    )
    write(installer, s)

print("BOUNTY CLIENT 1.0.22 backgrounds, menu, recording route, settings and mobile defaults applied.")
