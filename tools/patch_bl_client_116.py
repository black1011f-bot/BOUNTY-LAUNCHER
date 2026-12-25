#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.15: fix real routes, live Stretch propagation, account layout, glass and game loading art."""
from pathlib import Path
import re
import shutil
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("1.0.15 required source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, content: str) -> None:
    path = APP / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(label + ": expected one source anchor, found " + str(count))
    return source.replace(old, new, 1)

def merge_tsv(path: Path, entries: list[tuple[str, str]]) -> None:
    if not path.is_file():
        raise SystemExit("Missing translation dictionary: " + str(path))
    lines = path.read_text(encoding="utf-8").splitlines()
    for key, value in entries:
        replacement = key + "\t" + value
        matches = [i for i, line in enumerate(lines) if line.partition("\t")[0] == key]
        if matches:
            lines[matches[0]] = replacement
            for i in reversed(matches[1:]):
                del lines[i]
        else:
            lines.append(replacement)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

# A. The 1.0.14 menu used BoxWithConstraints.maxHeight from inside an AnimatedVisibility
# content lambda. Capture the value in the BoxWithConstraints scope before entering it.
chrome_rel = JAVA + "/ui/screens/BLLauncherChrome.kt"
chrome = read(chrome_rel)
chrome = once(
    chrome,
    "    BoxWithConstraints(modifier = modifier) {\n        Column(",
    "    BoxWithConstraints(modifier = modifier) {\n        val menuMaxHeight = (maxHeight * 0.78f).coerceAtLeast(190.dp)\n        Column(",
    "capture hamburger max height outside AnimatedVisibility"
)
chrome = once(
    chrome,
    ".heightIn(max = (maxHeight * 0.78f).coerceAtLeast(190.dp))",
    ".heightIn(max = menuMaxHeight)",
    "fix hamburger menu height scope"
)
chrome = chrome.replace("private val BLNavBlack = Color(0xF20A0C10)", "private val BLNavBlack = Color(0xCF0A0C10)")
chrome = chrome.replace("private val BLNavSurface = Color(0xFF171C23)", "private val BLNavSurface = Color(0xB8171C23)")
if "menuMaxHeight" not in chrome or ".heightIn(max = (maxHeight * 0.78f)" in chrome:
    raise SystemExit("Hamburger max-height compile fix was not applied.")
write(chrome_rel, chrome)

# B. Every visible hamburger action must lead to a real screen. About opens the actual
# About dialog; Graphics is an alias for the unified FPS page, never a separate section.
dashboard_rel = JAVA + "/ui/screens/DashboardScreen.kt"
dashboard = read(dashboard_rel)

# Add a dedicated About-dialog state at DashboardScreen scope so the global hamburger
# does not depend on state owned by any individual tab or branding template variant.
const_dummy = ""
current_tab_anchor = '    var currentTab by remember { mutableStateOf("home") }\n'
if current_tab_anchor not in dashboard:
    raise SystemExit("Dashboard currentTab state anchor is missing.")
if "showBLQuickAbout" not in dashboard:
    dashboard = dashboard.replace(
        current_tab_anchor,
        current_tab_anchor + "    var showBLQuickAbout by remember { mutableStateOf(false) }\n",
        1
    )

# Put the actual About dialog at the dashboard root, before the tab-dependent screen branches.
about_insert_anchor = '    val pendingImport by NuxAddonImportManager.pendingImport.collectAsState()\n'
about_dialog_block = """    if (showBLQuickAbout) {
        NuxAboutDialog(onDismissRequest = { showBLQuickAbout = false })
    }

"""
if about_insert_anchor in dashboard and "if (showBLQuickAbout)" not in dashboard:
    dashboard = dashboard.replace(about_insert_anchor, about_insert_anchor + about_dialog_block, 1)
elif "if (showBLQuickAbout)" not in dashboard:
    fallback_anchor = '    var showAboutDialog by remember { mutableStateOf(false) }\n'
    if fallback_anchor not in dashboard:
        raise SystemExit("Dashboard root insertion point for About dialog is missing.")
    dashboard = dashboard.replace(fallback_anchor, fallback_anchor + about_dialog_block, 1)

# Move the global section callback out of the non-home branch so the GUI editor can use it too.
callback_match = re.search(
    r'(?ms)^    val openBLSection: \(String\) -> Unit = \{ route ->\n[\s\S]*?^    \}\n',
    dashboard
)
if callback_match is None:
    raise SystemExit("Could not isolate the global section callback.")
callback_block = callback_match.group(0)
dashboard = dashboard[:callback_match.start()] + dashboard[callback_match.end():]
callback_insert_anchor = '    val pendingImport by NuxAddonImportManager.pendingImport.collectAsState()\n'
if callback_insert_anchor not in dashboard:
    raise SystemExit("Dashboard state insertion point for global navigation is missing.")
dashboard = dashboard.replace(callback_insert_anchor, callback_insert_anchor + callback_block, 1)

dashboard = once(
    dashboard,
    '"about" -> currentTab = "settings"',
    '"about" -> showBLQuickAbout = true',
    "open About dialog from global hamburger"
)

route_anchor = '                            "mods" -> ModsScreen(\n'
route_block = """                            "versions" -> BLVersionsPage(
                                instances = instances,
                                selectedId = selectedInstance?.id,
                                onSelect = { inst ->
                                    InstanceManager.selectInstance(inst)
                                    currentTab = "home"
                                },
                                onCreate = { currentTab = "create_instance" },
                                onEdit = { inst ->
                                    InstanceManager.selectInstance(inst)
                                    showEditInstanceDialog = true
                                },
                                onPlay = { inst ->
                                    InstanceManager.selectInstance(inst)
                                    startInstance(inst)
                                },
                                onDelete = { inst -> instanceToDelete = inst },
                                modifier = Modifier.fillMaxSize()
                            )
                            "stretch" -> BLStretchSettingsScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
                            "fps", "graphics" -> BLFpsSettingsScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
                            "crosshair" -> BLCrosshairSettingsScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
"""
dashboard = once(dashboard, route_anchor, route_block + route_anchor, "connect all real BOUNTY destinations")
for token in (
    '"versions" -> BLVersionsPage(',
    '"stretch" -> BLStretchSettingsScreen(',
    '"fps", "graphics" -> BLFpsSettingsScreen(',
    '"crosshair" -> BLCrosshairSettingsScreen(',
    '"about" -> showBLQuickAbout = true'
):
    if token not in dashboard:
        raise SystemExit("A launcher destination is not connected: " + token)
write(dashboard_rel, dashboard)

# C. Stretch is native and must react while a game process is open. GameActivity runs in
# :game, so use a package-scoped, non-exported broadcast instead of a process-local callback.
prefs_rel = JAVA + "/core/settings/BLStretchPrefs.kt"
prefs = read(prefs_rel)
if "ACTION_STRETCH_CHANGED" not in prefs:
    prefs = prefs.replace(
        "import android.content.Context",
        "import android.content.Context\nimport android.content.Intent",
        1
    )
    prefs = once(
        prefs,
        'object BLStretchPrefs {\n    private const val PREFS = "bl_client_stretch"',
        'object BLStretchPrefs {\n    const val ACTION_STRETCH_CHANGED = "com.bountygaming.blclient.action.STRETCH_CHANGED"\n    private const val PREFS = "bl_client_stretch"',
        "add cross-process Stretch action"
    )
    prefs = once(
        prefs,
        """            .putString("mode", if (config.mode == "proportional") "proportional" else "free")
            .apply()
    }
}""",
        """            .putString("mode", if (config.mode == "proportional") "proportional" else "free")
            .apply()
        context.applicationContext.sendBroadcast(
            Intent(ACTION_STRETCH_CHANGED)
                .setPackage(context.packageName)
                .putExtra("enabled", config.enabled)
                .putExtra("width", config.widthPercent)
                .putExtra("height", config.heightPercent)
                .putExtra("mode", config.mode)
        )
    }
}""",
        "broadcast saved Stretch changes to the game process"
    )
write(prefs_rel, prefs)

game_rel = JAVA + "/GameActivity.kt"
game = read(game_rel)
if "val stretch = BLStretchPrefs.load(this)" in game:
    game = once(
        game,
        "val stretch = BLStretchPrefs.load(this)",
        "val stretch = stretchOverride ?: BLStretchPrefs.load(this)",
        "use live Stretch configuration in game surface sizing"
    )
else:
    raise SystemExit("Native Stretch surface sizing method was not found.")
if "import android.content.BroadcastReceiver" not in game:
    game = game.replace(
        "import android.content.Context\n",
        "import android.content.Context\nimport android.content.BroadcastReceiver\nimport android.content.IntentFilter\n",
        1
    )
if "import com.israadev.nuxlauncher.core.settings.BLStretchConfig" not in game:
    game = game.replace(
        "import com.israadev.nuxlauncher.core.settings.BLStretchPrefs\n",
        "import com.israadev.nuxlauncher.core.settings.BLStretchPrefs\nimport com.israadev.nuxlauncher.core.settings.BLStretchConfig\n",
        1
    )
receiver = """    private var stretchOverride: BLStretchConfig? = null
    private val blStretchSettingsReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context, intent: Intent?) {
            intent ?: return
            stretchOverride = BLStretchConfig(
                enabled = intent.getBooleanExtra("enabled", false),
                widthPercent = intent.getFloatExtra("width", 100f),
                heightPercent = intent.getFloatExtra("height", 100f),
                mode = intent.getStringExtra("mode") ?: "free"
            )
            window.decorView.post {
                if (surfaceHolderRef != null || gameTextureView?.surfaceTexture != null) {
                    runCatching { pushResolutionToSurface("Растяг") }
                }
            }
        }
    }
    private var blStretchReceiverRegistered = false

"""
if "private val blStretchSettingsReceiver" not in game:
    game = once(
        game,
        "class GameActivity : ComponentActivity(), SurfaceHolder.Callback {\n",
        "class GameActivity : ComponentActivity(), SurfaceHolder.Callback {\n" + receiver,
        "install live Stretch receiver"
    )
if "BLStretchPrefs.ACTION_STRETCH_CHANGED" not in game:
    game = once(
        game,
        "        super.onCreate(savedInstanceState)\n",
        """        super.onCreate(savedInstanceState)
        try {
            stretchOverride = BLStretchPrefs.load(this)
            androidx.core.content.ContextCompat.registerReceiver(
                this,
                blStretchSettingsReceiver,
                IntentFilter(BLStretchPrefs.ACTION_STRETCH_CHANGED),
                androidx.core.content.ContextCompat.RECEIVER_NOT_EXPORTED
            )
            blStretchReceiverRegistered = true
        } catch (e: Throwable) {
            LoggerBridge.append("▷ [Stretch] Receiver registration failed: " + e.message)
        }
""",
        "register live Stretch receiver"
    )
destroy_anchor = "    override fun onDestroy() {\n        super.onDestroy()\n"
if "blStretchReceiverRegistered" not in game:
    game = once(
        game,
        destroy_anchor,
        """    override fun onDestroy() {
        if (blStretchReceiverRegistered) {
            runCatching { unregisterReceiver(blStretchSettingsReceiver) }
            blStretchReceiverRegistered = false
        }
        super.onDestroy()
""",
        "unregister live Stretch receiver"
    )
write(game_rel, game)

stretch_screen_rel = JAVA + "/ui/screens/BLStretchSettingsScreen.kt"
stretch_screen = read(stretch_screen_rel)
stretch_screen = stretch_screen.replace(
    "modifier.fillMaxSize().background(Color.Black).verticalScroll(rememberScrollState()).padding(16.dp)",
    "modifier.fillMaxSize().background(Color.Transparent).verticalScroll(rememberScrollState()).padding(16.dp)"
)
stretch_screen = stretch_screen.replace(
    "Встроенная функция клиента — работает на Vanilla без модов.",
    "Изменения сохраняются сразу; при открытой игре растяг применяется без перезапуска."
)
stretch_screen = stretch_screen.replace(
    "Применяется автоматически при следующем запуске игры. Fabric, Forge и NeoForge не требуются.",
    "Сохраняется автоматически и применяется в открытой игре сразу. Fabric, Forge и NeoForge не требуются."
)
write(stretch_screen_rel, stretch_screen)

# D. Make the account pane match the requested landscape layout: names and account identity
# stay in the left list; the right pane is only the rotatable 3D skin and its actions.
accounts_rel = JAVA + "/ui/screens/AccountsScreen.kt"
accounts = read(accounts_rel)
header_start = accounts.find("        // Baris atas: navigasi di kiri, tambah akun di kanan")
header_end = accounts.find("        if (accounts.isEmpty())", header_start)
new_header = """        Row(
            modifier = Modifier.fillMaxWidth().padding(bottom = 10.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column(modifier = Modifier.weight(1f)) {
                Text(
                    "АККАУНТЫ",
                    color = AmberUi.Text,
                    fontWeight = FontWeight.ExtraBold,
                    fontSize = 17.sp
                )
                Text(
                    "Профили и внешний вид персонажа",
                    color = AmberUi.TextDim,
                    fontSize = 10.sp
                )
            }
            AmberPillButton(
                text = "Добавить аккаунт",
                icon = Icons.Outlined.Add,
                onClick = { showAddAccountDialog = true }
            )
        }

"""
if header_start >= 0 and header_end > header_start:
    accounts = accounts[:header_start] + new_header + accounts[header_end:]
else:
    # Some earlier patch revisions use a different header comment.
    nav_match = re.search(
        r'(?ms)^[ \t]*AmberNavPill\([\s\S]*?^[ \t]*\)[ \t]*\n[ \t]*Spacer\(modifier = Modifier\.weight\(1f\)\)',
        accounts
    )
    if nav_match:
        left_title = """            Column(modifier = Modifier.weight(1f)) {
                Text("АККАУНТЫ", color = AmberUi.Text, fontWeight = FontWeight.ExtraBold, fontSize = 17.sp)
                Text("Профили и внешний вид персонажа", color = AmberUi.TextDim, fontSize = 10.sp)
            }
            Spacer(modifier = Modifier.weight(1f))"""
        accounts = accounts[:nav_match.start()] + left_title + accounts[nav_match.end():]
    elif "АККАУНТЫ" not in accounts:
        lazy_anchor = accounts.find("                LazyColumn(")
        if lazy_anchor >= 0:
            accounts = accounts[:lazy_anchor] + '                    Text("АККАУНТЫ", color = AmberUi.Text, fontWeight = FontWeight.Bold, fontSize = 12.sp)\n' + accounts[lazy_anchor:]
        else:
            raise SystemExit("Could not locate the account list column for its left-side title.")


detail_start = accounts.find("@Composable\nprivate fun AccountDetailCard(")
identity_start = accounts.find(
    "        Row(\n            modifier = Modifier\n                .align(Alignment.TopStart)",
    detail_start
)
actions_start = accounts.find(
    "\n        Row(\n            modifier = Modifier\n                .align(Alignment.BottomCenter)",
    identity_start
)
if identity_start >= 0 and actions_start > identity_start:
    accounts = accounts[:identity_start] + accounts[actions_start:]
elif identity_start >= 0:
    raise SystemExit("Could not isolate the account identity overlay above the 3D skin.")
if "BLAccountSkinViewer(" not in accounts or "AccountListCard(" not in accounts:
    raise SystemExit("Account list or 3D skin viewer disappeared during layout update.")
write(accounts_rel, accounts)

# E. Liquid-glass treatment across the BOUNTY-specific pages.
fps_rel = JAVA + "/ui/screens/BLFpsSettingsScreen.kt"
fps = read(fps_rel)
fps = fps.replace(".background(Color(0xFF080A0D))", ".background(Color.Transparent)")
write(fps_rel, fps)

versions_rel = JAVA + "/ui/screens/BLInstalledVersions.kt"
versions = read(versions_rel)
for old, new in (
    ("private val BLVersionBg = Color(0xFF080A0D)", "private val BLVersionBg = Color.Transparent"),
    ("private val BLVersionPanel = Color(0xFF12161B)", "private val BLVersionPanel = Color(0xB812161B)"),
    ("private val BLVersionCard = Color(0xFF171C22)", "private val BLVersionCard = Color(0xB8171C22)"),
    ("private val BLVersionSelected = Color(0xFF20262E)", "private val BLVersionSelected = Color(0xC020262E)")
):
    versions = versions.replace(old, new)
write(versions_rel, versions)

home_rel = JAVA + "/ui/screens/BLHomeScene.kt"
home = read(home_rel)
home = re.sub(
    r'\n\s*HomeMenuRow\("Графика"\)\s*\{\s*menuExpanded = false\s*onNavigate\("graphics"\)\s*\}\s*',
    "\n",
    home,
    count=1
)
home = home.replace(
    ".heightIn(min = 84.dp, max = (maxHeight * 0.34f).coerceIn(110.dp, 174.dp))",
    ".heightIn(min = 84.dp, max = (maxHeight * 0.40f).coerceIn(130.dp, 210.dp))"
)
if 'HomeMenuRow("Графика")' in home:
    raise SystemExit("The duplicate Graphics item is still in the home hamburger.")
if "HomeInstalledVersionRow(" not in home or "LazyColumn(" not in home:
    raise SystemExit("The home installed-version selector no longer scrolls.")
write(home_rel, home)

# F. Use the user's existing BOUNTY profile photo as the in-game loading background.
photo_source = ROOT / "BOUNTY-LAUNCHER-MOBILE/app/src/main/res/drawable-nodpi/bounty_launcher_user.webp"
if not photo_source.is_file() or photo_source.stat().st_size < 4096:
    raise SystemExit("The existing BOUNTY user photo asset is missing or unexpectedly small.")
with Image.open(photo_source) as photo:
    photo.verify()
photo_target = APP / "src/main/res/drawable-nodpi/bl_game_loading_user.webp"
photo_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(photo_source, photo_target)

loading_rel = JAVA + "/ui/components/GameLoadingOverlay.kt"
loading = read(loading_rel)
if "import androidx.compose.ui.res.painterResource" not in loading:
    loading = loading.replace(
        "import androidx.compose.ui.platform.LocalContext\n",
        "import androidx.compose.ui.platform.LocalContext\nimport androidx.compose.ui.res.painterResource\nimport com.israadev.nuxlauncher.R\n",
        1
    )
panorama_block = """        panorama.value?.let { image ->
            Image(
                bitmap = image,
                contentDescription = null,
                contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxSize()
            )
        }
"""
photo_block = """        Image(
            painter = painterResource(id = R.drawable.bl_game_loading_user),
            contentDescription = "BOUNTY CLIENT",
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize()
        )
"""
if "R.drawable.bl_loading_background" not in loading:
    loading = once(loading, panorama_block, photo_block, "replace Minecraft panorama with the user's BOUNTY photo")
else:
    # The static BOUNTY loading scene already uses the selected full-screen image.
    # Do not reintroduce the old per-version panorama or replace the chosen background.
    if "painter = painterResource(R.drawable.bl_loading_background)" not in loading:
        raise SystemExit("Static Minecraft loading image reference is incomplete.")
write(loading_rel, loading)

# G. Give the opening animation a clearer scale-in and let the progress motion finish before fading.
intro_rel = JAVA + "/ui/screens/BLLaunchExperience.kt"
intro = read(intro_rel)
if "import androidx.compose.animation.scaleIn" not in intro:
    intro = intro.replace(
        "import androidx.compose.animation.slideInHorizontally\n",
        "import androidx.compose.animation.slideInHorizontally\nimport androidx.compose.animation.scaleIn\n",
        1
    )
intro = intro.replace("delay(2480)", "delay(2820)")
intro = once(
    intro,
    "enter = fadeIn(tween(520)) + slideInHorizontally(tween(520)) { it / 14 }",
    "enter = fadeIn(tween(520)) + scaleIn(tween(680, delayMillis = 100), initialScale = 0.78f) + slideInHorizontally(tween(560)) { it / 14 }",
    "upgrade the startup title reveal"
)
intro = intro.replace('Text("BL-Client", color = BLIntroWhite', 'Text("BOUNTY CLIENT", color = BLIntroWhite')
intro = intro.replace('Text("ЗАГРУЗКА BL-CLIENT", color = Color.White', 'Text("ЗАПУСК BOUNTY CLIENT", color = Color.White')
write(intro_rel, intro)

# H. Complete the BOUNTY-specific RU/EN copy for screens, menus, loading, and account layout.
en_source = ROOT / "BL-CLIENT-ANDROID/assets/bl_en_ui.tsv"
entries = [
    ("АККАУНТЫ", "ACCOUNTS"),
    ("Профили и внешний вид персонажа", "Profiles and character appearance"),
    ("Добавить аккаунт", "Add account"),
    ("Профиль игры", "Game profile"),
    ("Производительность и графика Minecraft", "Minecraft performance and graphics"),
    ("Графика Minecraft", "Minecraft graphics"),
    ("Дальность прорисовки", "Render distance"),
    ("Дальность симуляции", "Simulation distance"),
    ("Ограничение FPS", "FPS limit"),
    ("Вертикальная синхронизация", "VSync"),
    ("Частицы", "Particles"),
    ("Облака", "Clouds"),
    ("Сглаживание", "Anti-aliasing"),
    ("Быстро", "Fast"),
    ("Красиво", "Fancy"),
    ("Минимум", "Minimal"),
    ("Растяг", "Stretch"),
    ("Настройка растяга", "Stretch settings"),
    ("Встроенная функция клиента — работает на Vanilla без модов.", "Built-in client feature; works on Vanilla without mods."),
    ("Изменения сохраняются сразу; при открытой игре растяг применяется без перезапуска.", "Changes save immediately; when the game is open, Stretch applies without restarting."),
    ("Ширина", "Width"),
    ("Высота", "Height"),
    ("Пропорционально", "Proportional"),
    ("Свободный режим", "Free mode"),
    ("Сбросить настройки", "Reset settings"),
    ("Главная", "Home"),
    ("Мои версии", "My versions"),
    ("БИБЛИОТЕКА  /  MINECRAFT JAVA", "LIBRARY  /  MINECRAFT JAVA"),
    ("Управляй игровыми сборками и выбирай, какую запустить.", "Manage your game instances and choose which one to launch."),
    ("СОЗДАТЬ НОВУЮ СБОРКУ", "CREATE NEW INSTANCE"),
    ("УСТАНОВЛЕНО", "INSTALLED"),
    ("ОЖИДАЮТ", "PENDING"),
    ("Название, версия или загрузчик", "Name, version or loader"),
    ("Все", "All"),
    ("Установлено", "Installed"),
    ("Ожидают", "Pending"),
    ("СБРОС", "RESET"),
    ("УСТАНОВЛЕННЫЕ ВЕРСИИ", "INSTALLED VERSIONS"),
    ("Пока нет загруженных версий Minecraft", "No Minecraft versions installed yet"),
    ("Добавить версию", "Add version"),
    ("ЗАПУСК BOUNTY CLIENT", "STARTING BOUNTY CLIENT"),
    ("РАЗДЕЛЫ КЛИЕНТА", "CLIENT SECTIONS"),
    ("Изменить скин", "Change skin"),
    ("Скины", "Skins"),
    ("Обновить", "Refresh"),
    ("Удалить", "Delete"),
    ("Авторизация обновлена", "Authentication refreshed"),
    ("Не удалось обновить авторизацию", "Failed to refresh authentication"),
    ("Открыть меню", "Open menu"),
    ("Закрыть меню", "Close menu")
]
merge_tsv(en_source, entries)
en_target = APP / "src/main/assets/bl_en_ui.tsv"
en_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(en_source, en_target)

ru_source = ROOT / "BL-CLIENT-ANDROID/assets/bl_ru_ui.tsv"
ru_entries = [
    ("Home", "Главная"),
    ("Accounts", "Аккаунты"),
    ("Profiles and character appearance", "Профили и внешний вид персонажа"),
    ("Add account", "Добавить аккаунт"),
    ("Game profile", "Профиль игры"),
    ("Minecraft performance and graphics", "Производительность и графика Minecraft"),
    ("Render distance", "Дальность прорисовки"),
    ("Simulation distance", "Дальность симуляции"),
    ("FPS limit", "Ограничение FPS"),
    ("VSync", "Вертикальная синхронизация"),
    ("Anti-aliasing", "Сглаживание"),
    ("Stretch settings", "Настройка растяга"),
    ("Changes save immediately; when the game is open, Stretch applies without restarting.", "Изменения сохраняются сразу; при открытой игре растяг применяется без перезапуска."),
    ("Width", "Ширина"),
    ("Height", "Высота"),
    ("Proportional", "Пропорционально"),
    ("Free mode", "Свободный режим"),
    ("Reset settings", "Сбросить настройки"),
    ("My versions", "Мои версии"),
    ("Manage your game instances and choose which one to launch.", "Управляй игровыми сборками и выбирай, какую запустить."),
    ("CREATE NEW INSTANCE", "СОЗДАТЬ НОВУЮ СБОРКУ"),
    ("INSTALLED", "УСТАНОВЛЕНО"),
    ("PENDING", "ОЖИДАЮТ"),
    ("Name, version or loader", "Название, версия или загрузчик"),
    ("STARTING BOUNTY CLIENT", "ЗАПУСК BOUNTY CLIENT"),
    ("CLIENT SECTIONS", "РАЗДЕЛЫ КЛИЕНТА"),
    ("Change skin", "Изменить скин"),
    ("Refresh", "Обновить"),
    ("Delete", "Удалить"),
    ("Authentication refreshed", "Авторизация обновлена"),
    ("Failed to refresh authentication", "Не удалось обновить авторизацию")
]
merge_tsv(ru_source, ru_entries)
ru_target = APP / "src/main/assets/lang/ru/bl-client.tsv"
ru_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(ru_source, ru_target)

# I. Integration checks.
for token in (
    '"versions" -> BLVersionsPage(',
    '"stretch" -> BLStretchSettingsScreen(',
    '"fps", "graphics" -> BLFpsSettingsScreen(',
    '"crosshair" -> BLCrosshairSettingsScreen(',
    '"about" -> showBLQuickAbout = true',
    "BLStretchPrefs.ACTION_STRETCH_CHANGED",
    "blStretchSettingsReceiver",
    "R.drawable.bl_loading_background",
    "painterResource",
    "АККАУНТЫ"
):
    joined = "\n".join((dashboard, game, loading, accounts, intro, stretch_screen))
    if token not in joined:
        raise SystemExit("1.0.15 integration check failed: " + token)
if ".heightIn(max = menuMaxHeight)" not in chrome:
    raise SystemExit("The hamburger max-height scope issue remains.")
if 'HomeMenuRow("Графика")' in home:
    raise SystemExit("Graphics still appears as a separate home section.")
if "BLAccountSkinViewer(" not in accounts:
    raise SystemExit("The 3D skin preview was removed.")
print("BOUNTY CLIENT 1.0.15: functional routes, working About dialog, live cross-process Stretch updates, account list left/3D skin right, translucent pages, user-photo game loading screen, improved intro and RU/EN labels.")
