#!/usr/bin/env python3
from pathlib import Path
import re, shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"

def once(path, old, new, label):
    s = path.read_text(encoding="utf-8")
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"{label}: expected one anchor, found {n}")
    path.write_text(s.replace(old, new, 1), encoding="utf-8")

def copy_ui(name, destination):
    src = ROOT / "BL-CLIENT-ANDROID" / name
    dst = APP / destination
    if not src.is_file():
        raise SystemExit(f"Missing BL-Client UI source: {src}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)

# BL-owned dialogs; crash analysis panel is replaced by a small toast.
copy_ui("BLDownloadProgressDialog.kt", "src/main/java/com/israadev/nuxlauncher/ui/dialogs/NuxDownloadProgressDialog.kt")
copy_ui("NuxCrashDialog.kt", "src/main/java/com/israadev/nuxlauncher/ui/dialogs/NuxCrashDialog.kt")

# The old crash came from invalid legacy image references (including TY.jpg / 5i.webp).
# Bundled Android drawable resources are valid and are required for the supplied BOUNTY
# wallpapers. Do not ban painterResource globally: that also blocks safe compiled resources
# such as R.drawable.bl_home_background and R.drawable.bl_loading_background.
splash = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/BLLaunchExperience.kt"
s = splash.read_text(encoding="utf-8")
if any(x in s for x in ("TY.jpg", "5i.webp")):
    raise SystemExit("Legacy broken splash image reference remains.")

# Scan all Kotlin sources for the exact broken legacy paths only. Bundled drawables are
# allowed; later media integration steps verify that each referenced resource is packaged.
unsafe_splash_refs = []
for source in APP.rglob("*.kt"):
    try:
        source_text = source.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        continue
    if "TY.jpg" in source_text or "5i.webp" in source_text:
        unsafe_splash_refs.append(str(source.relative_to(APP)))
if unsafe_splash_refs:
    raise SystemExit("Broken legacy image references found: " + ", ".join(unsafe_splash_refs))

# Pause and resume the existing InstallSession. It remains alive if the dialog is hidden.
session = APP / "src/main/java/com/israadev/nuxlauncher/core/download/InstallSession.kt"
once(session,
    """    var active by mutableStateOf(false)
        private set

    var targetName by mutableStateOf("")""",
    """    var active by mutableStateOf(false)
        private set

    @Volatile private var pauseRequested = false
    @Volatile private var cancelRequested = false
    var paused by mutableStateOf(false)
        private set

    var targetName by mutableStateOf("")""",
    "session state")
once(session,
    """        failure = null
        active = true
        targetName = name""",
    """        failure = null
        pauseRequested = false
        cancelRequested = false
        paused = false
        active = true
        targetName = name""",
    "session start state")
once(session,
    """            if (job === started) {
                job = null
                active = false
            }""",
    """            if (job === started) {
                job = null
                active = false
                pauseRequested = false
                cancelRequested = false
                paused = false
            }""",
    "session completion state")
once(session,
    """    /** Membatalkan pemasangan berjalan. Berkas yang sudah selesai tetap dipakai pada UNDUH berikutnya. */
    fun cancel(): Boolean {""",
    """    fun pause(): Boolean {
        if (!active || paused || cancelRequested) return false
        pauseRequested = true
        paused = true
        return true
    }

    fun resume(): Boolean {
        if (!active || !paused || cancelRequested) return false
        pauseRequested = false
        paused = false
        return true
    }

    fun isCancellationRequested(): Boolean = cancelRequested

    fun checkpointBlocking() {
        if (cancelRequested) throw CancellationException("Download cancelled")
        while (pauseRequested) {
            if (cancelRequested) throw CancellationException("Download cancelled")
            try { Thread.sleep(100L) } catch (e: InterruptedException) {
                Thread.currentThread().interrupt()
                throw CancellationException("Download cancelled")
            }
        }
        if (cancelRequested) throw CancellationException("Download cancelled")
    }

    /** Membatalkan pemasangan berjalan. Berkas yang sudah selesai tetap dipakai pada UNDUH berikutnya. */
    fun cancel(): Boolean {""",
    "pause/resume methods")
once(session,
    """        job = null
        active = false
        running.cancel()""",
    """        cancelRequested = true
        pauseRequested = false
        paused = false
        job = null
        active = false
        running.cancel()""",
    "cancel state")

# Pause at the actual blocking HTTP read in MinecraftDownloader; keep the partial temp file.
downloader = APP / "src/main/java/com/israadev/nuxlauncher/core/download/MinecraftDownloader.kt"
once(downloader,
    """                                    val read = input.read(buffer)
                                    if (read < 0) break
                                    output.write(buffer, 0, read)""",
    """                                    InstallSession.checkpointBlocking()
                                    val read = input.read(buffer)
                                    InstallSession.checkpointBlocking()
                                    if (read < 0) break
                                    output.write(buffer, 0, read)""",
    "HTTP chunk pause checkpoint")
dtext = downloader.read_text(encoding="utf-8")
dtext, n = re.subn(
    r"(} catch \(e: Exception\) \{\s+)(lastError = e)",
    r"\1if (InstallSession.isCancellationRequested() || Thread.currentThread().isInterrupted) throw e\n                    \2",
    dtext, count=1
)
if n != 1:
    raise SystemExit("Downloader cancellation retry guard was not inserted.")
downloader.write_text(dtext, encoding="utf-8")

# Dashboard: minimized download chip, plus pause/resume/cancel callbacks.
dashboard = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/DashboardScreen.kt"
d = dashboard.read_text(encoding="utf-8")
if "import com.israadev.nuxlauncher.ui.dialogs.DownloadMiniBar" not in d:
    d = d.replace(
        "import com.israadev.nuxlauncher.ui.dialogs.NuxDownloadProgressDialog",
        "import com.israadev.nuxlauncher.ui.dialogs.NuxDownloadProgressDialog\nimport com.israadev.nuxlauncher.ui.dialogs.DownloadMiniBar",
        1
    )
dashboard.write_text(d, encoding="utf-8")
once(dashboard,
    """    val isDownloading = InstallSession.active
    // Kemajuan dibaca hanya oleh dialog unduhan, sehingga tiap kemajuan tidak menggambar ulang seluruh layar Home.
    val dl = InstallSession.progress""",
    """    val isDownloading = InstallSession.active
    val downloadPaused = InstallSession.paused
    var showDownloadDialog by remember { mutableStateOf(true) }
    LaunchedEffect(isDownloading) { if (isDownloading) showDownloadDialog = true }
    // Kemajuan dibaca hanya oleh dialog unduhan, sehingga tiap kemajuan tidak menggambar ulang seluruh layar Home.
    val dl = InstallSession.progress""",
    "download dialog state")
once(dashboard,
    """            if (false && christmasDecor) {
                ChristmasGarlandLayer(compact = currentTab != "home" || launcherSettings.desktopMode)
            }
        }""",
    """            if (christmasDecor) {
                ChristmasGarlandLayer(compact = currentTab != "home" || launcherSettings.desktopMode)
            }
            if (isDownloading && !showDownloadDialog) {
                DownloadMiniBar(
                    instanceName = InstallSession.targetName,
                    progress = dl.progress,
                    paused = downloadPaused,
                    onClick = { showDownloadDialog = true },
                    modifier = Modifier.align(Alignment.TopCenter).padding(top = 14.dp)
                )
            }
        }""",
    "download mini bar")
once(dashboard,
    """        // Download Progress Dialog
        if (isDownloading) {
            DownloadDialogHost(name = InstallSession.targetName, state = dl, onCancel = { cancelInstall() })
        }""",
    """        if (isDownloading && showDownloadDialog) {
            DownloadDialogHost(
                name = InstallSession.targetName,
                state = dl,
                paused = downloadPaused,
                onDismiss = { showDownloadDialog = false },
                onPauseResume = { if (downloadPaused) InstallSession.resume() else InstallSession.pause() },
                onCancel = { cancelInstall() }
            )
        }""",
    "download action buttons")
host = re.compile(r"@Composable\nprivate fun DownloadDialogHost\([^\n]*\n[\s\S]*?\n}\n", re.MULTILINE)
host_replacement = """@Composable
private fun DownloadDialogHost(name: String, state: InstallSession.Progress, paused: Boolean,
    onDismiss: () -> Unit, onPauseResume: () -> Unit, onCancel: () -> Unit) {
    NuxDownloadProgressDialog(
        instanceName = name,
        progress = state.progress,
        message = state.message,
        paused = paused,
        onDismissRequest = onDismiss,
        onPauseResume = onPauseResume,
        onCancel = onCancel
    )
}
"""
d = dashboard.read_text(encoding="utf-8")
d, n = host.subn(host_replacement, d, count=1)
if n != 1:
    raise SystemExit("DownloadDialogHost was not updated.")
dashboard.write_text(d, encoding="utf-8")

# Permission explanation + runtime permission request once, and adaptive phone/tablet orientation.
manifest = APP / "src/main/AndroidManifest.xml"
m = manifest.read_text(encoding="utf-8")
if "android.permission.SYSTEM_ALERT_WINDOW" not in m:
    m = m.replace(
        '<uses-permission android:name="android.permission.POST_NOTIFICATIONS" />',
        '<uses-permission android:name="android.permission.POST_NOTIFICATIONS" />\n    <uses-permission android:name="android.permission.SYSTEM_ALERT_WINDOW" />',
        1
    )
m, n = re.subn(
    r'(<activity\s+android:name="\.MainActivity"[\s\S]*?android:screenOrientation=")[^"]+(")',
    r'\1unspecified\2', m, count=1
)
if n != 1:
    raise SystemExit("MainActivity manifest orientation was not changed.")
manifest.write_text(m, encoding="utf-8")

main = APP / "src/main/java/com/israadev/nuxlauncher/MainActivity.kt"
mt = main.read_text(encoding="utf-8")

# Use BL's translated Text component inside the permission explanation.
if "import com.israadev.nuxlauncher.ui.i18n.Text" not in mt:
    mt = mt.replace(
        "import com.israadev.nuxlauncher.ui.i18n.AmberLanguageHost",
        "import com.israadev.nuxlauncher.ui.i18n.AmberLanguageHost\nimport com.israadev.nuxlauncher.ui.i18n.Text",
        1
    )

# Persist the one-time permission flag in MainActivity's companion object.
key_anchor = '        const val KEY_STORAGE_INTRO_DONE = "storage_intro_done"'
if "KEY_BL_PERMISSION_INTRO_DONE" not in mt:
    if key_anchor not in mt:
        raise SystemExit("MainActivity permission preference anchor is missing.")
    mt = mt.replace(
        key_anchor,
        key_anchor + '\n        const val KEY_BL_PERMISSION_INTRO_DONE = "bl_runtime_permissions_intro_done"',
        1
    )

# Let phones stay portrait and tablets use landscape-responsive layout.
orientation_anchor = """        super.onCreate(savedInstanceState)

        applySystemBars()"""
if "SCREEN_ORIENTATION_SENSOR_PORTRAIT" not in mt:
    if orientation_anchor not in mt:
        raise SystemExit("MainActivity onCreate orientation anchor is missing.")
    mt = mt.replace(
        orientation_anchor,
        """        super.onCreate(savedInstanceState)

        requestedOrientation = if (resources.configuration.smallestScreenWidthDp >= 600) {
            android.content.pm.ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
        } else {
            android.content.pm.ActivityInfo.SCREEN_ORIENTATION_SENSOR_PORTRAIT
        }
        applySystemBars()""",
        1
    )

# Permission helper methods must be members of MainActivity, not Composable-local functions.
helpers_anchor = "    private fun storageAccessGranted(): Boolean ="
helpers = """
    private fun markBlPermissionsIntroDone() {
        getSharedPreferences(PREFS_NAME, MODE_PRIVATE).edit()
            .putBoolean(KEY_BL_PERMISSION_INTRO_DONE, true).apply()
    }

    private fun openOverlayPermissionSettings() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M && !Settings.canDrawOverlays(this)) {
            try {
                startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:" + packageName)))
            } catch (_: Throwable) {
            }
        }
    }

    private fun requestBlRuntimeCapabilities() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
            ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) {
            ActivityCompat.requestPermissions(this, arrayOf(Manifest.permission.POST_NOTIFICATIONS), 4187)
        } else {
            openOverlayPermissionSettings()
        }
    }

"""
if "private fun requestBlRuntimeCapabilities()" not in mt:
    if helpers_anchor not in mt:
        raise SystemExit("MainActivity storage helper insertion anchor is missing.")
    mt = mt.replace(helpers_anchor, helpers + helpers_anchor, 1)

# AndroidX Activity uses Array<String> for this override (not Array<out String>).
if "override fun onRequestPermissionsResult(" not in mt:
    callback_anchor = "    override fun onNewIntent(intent: Intent) {"
    callback = """    @Deprecated("Deprecated in Java")
    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 4187) openOverlayPermissionSettings()
    }

"""
    if callback_anchor not in mt:
        raise SystemExit("MainActivity permission callback insertion anchor is missing.")
    mt = mt.replace(callback_anchor, callback + callback_anchor, 1)

# IMPORTANT: write class members/imports before inserting the Compose permission prompt.
main.write_text(mt, encoding="utf-8")

permission_anchor = "                            AmberWhatsNewPrompt(enabled = introDone && migrationIdle && !updateOpen && welcomeDone)"
permission_ui = """                            AmberWhatsNewPrompt(enabled = introDone && migrationIdle && !updateOpen && welcomeDone)
                            var showBlPermissionIntro by remember {
                                mutableStateOf(!getSharedPreferences(PREFS_NAME, MODE_PRIVATE)
                                    .getBoolean(KEY_BL_PERMISSION_INTRO_DONE, false))
                            }
                            if (showBlPermissionIntro && introDone && migrationIdle && welcomeDone && !updateOpen) {
                                androidx.compose.material3.AlertDialog(
                                    onDismissRequest = {
                                        showBlPermissionIntro = false
                                        markBlPermissionsIntroDone()
                                    },
                                    title = { Text("Разрешения для BL-Client") },
                                    text = { Text("Разреши уведомления и показ поверх других приложений. Это нужно для панели управления и фоновой загрузки. Можно продолжить и без этих разрешений.") },
                                    confirmButton = {
                                        androidx.compose.material3.TextButton(onClick = {
                                            showBlPermissionIntro = false
                                            markBlPermissionsIntroDone()
                                            requestBlRuntimeCapabilities()
                                        }) { Text("Разрешить") }
                                    },
                                    dismissButton = {
                                        androidx.compose.material3.TextButton(onClick = {
                                            showBlPermissionIntro = false
                                            markBlPermissionsIntroDone()
                                        }) { Text("Позже") }
                                    }
                                )
                            }"""
once(main, permission_anchor, permission_ui, "first run permission prompt")

# Only RU / EN remain in the language picker.
settings = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt"
st = settings.read_text(encoding="utf-8")
st, n = re.subn(
    r"val languageOptions = listOf\([\s\S]*?\n\s*\)",
    'val languageOptions = listOf(\n        Tr.RU to "Русский",\n        Tr.EN to "English"\n    )',
    st, count=1
)
if n != 1:
    raise SystemExit("Russian/English language picker not found.")
settings.write_text(st, encoding="utf-8")

# Build RU -> EN fallback from the copied upstream EN -> RU dictionary.
source_tsv = APP / "src/main/assets/lang/ru/bl-client.tsv"
if not source_tsv.is_file():
    raise SystemExit("Russian BL phrase dictionary was not copied into assets.")
pairs = {}
for raw in source_tsv.read_text(encoding="utf-8").splitlines():
    if not raw or raw.startswith("#") or "\t" not in raw:
        continue
    english, russian = raw.split("\t", 1)
    if english.strip() and russian.strip():
        pairs.setdefault(russian.strip(), english.strip())
pairs.update({
    "ЗАГРУЗКА BL-CLIENT": "LOADING BL-CLIENT",
    "УСТАНОВКА MINECRAFT": "MINECRAFT INSTALLATION",
    "СВЕРНУТЬ — ЗАГРУЗКА ПРОДОЛЖИТСЯ": "MINIMIZE — DOWNLOAD WILL CONTINUE",
    "СВЕРНУТЬ": "MINIMIZE", "ПАУЗА": "PAUSE", "ПРОДОЛЖИТЬ": "RESUME",
    "ОТМЕНИТЬ УСТАНОВКУ": "CANCEL INSTALLATION", "ОТМЕНИТЬ": "CANCEL",
    "ЗАГРУЗКА MINECRAFT": "MINECRAFT DOWNLOAD",
    "СКАЧАНО ДЛЯ ТЕКУЩЕГО ЭТАПА": "DOWNLOADED FOR CURRENT STEP",
    "ОБРАБОТАНО ФАЙЛОВ": "FILES PROCESSED", "ТЕКУЩИЙ ЭТАП": "CURRENT STEP",
    "Подготовка файлов": "Preparing files",
    "Подготовка файлов Minecraft...": "Preparing Minecraft files...",
    "Установка продолжается в фоне, пока телефон включён и есть интернет.": "Installation continues in the background while your phone is on and connected to the internet.",
    "Разрешения для BL-Client": "BL-Client permissions",
    "Разреши уведомления и показ поверх других приложений. Это нужно для панели управления и фоновой загрузки. Можно продолжить и без этих разрешений.": "Allow notifications and display over other apps. This is used for controls and background downloads. You can continue without these permissions.",
    "Разрешить": "Allow", "Позже": "Later",
    "Minecraft завершил работу. Журнал сохранён.": "Minecraft stopped. The log has been saved.",
    "ПЕРВОЕ ЗНАКОМСТВО": "FIRST SETUP", "Настрой BL-Client под себя": "Customize BL-Client",
    "ПРОПУСТИТЬ": "SKIP", "НАЗАД": "BACK", "ЗАВЕРШИТЬ": "FINISH",
    "ПРОДОЛЖИТЬ": "CONTINUE", "СБОРКИ": "INSTANCES", "ВЕРСИИ": "VERSIONS",
    "ПРОФИЛЬ ИГРОКА": "PLAYER PROFILE", "ВЫБРАННАЯ СБОРКА": "SELECTED INSTANCE",
    "СОЗДАТЬ НОВУЮ СБОРКУ": "CREATE NEW INSTANCE", "ПАРАМЕТРЫ ЗАПУСКА": "LAUNCH OPTIONS",
    "АККАУНТЫ": "ACCOUNTS", "ВЫБРАТЬ СБОРКУ": "SELECT INSTANCE",
    "НАСТРОИТЬ СБОРКУ": "CONFIGURE INSTANCE", "MINECRAFT JAVA ДЛЯ ANDROID": "MINECRAFT JAVA FOR ANDROID",
    "Сборки, моды, управление и запуск — в одном приложении.": "Instances, mods, controls and launching — all in one app.",
})
english_tsv = APP / "src/main/assets/bl_en_ui.tsv"
english_tsv.parent.mkdir(parents=True, exist_ok=True)
english_tsv.write_text("\n".join(f"{ru}\t{en}" for ru, en in pairs.items()) + "\n", encoding="utf-8")

# B-Menu logo resource is drawn with ContentScale.Fit.
logo_source = ROOT / "BL-CLIENT-ANDROID/assets/bl_bmenu_logo.webp"
logo_target = APP / "src/main/res/drawable-nodpi/bl_bmenu_logo.webp"
if not logo_source.is_file():
    raise SystemExit("BL-Client B-Menu logo asset is missing.")
logo_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(logo_source, logo_target)

print("BL-Client 0.8.7 patches applied.")


# ---------------------------------------------------------------------------
# BL-Client 0.8.9: integrated online CurseForge website in the Mods section.
# ---------------------------------------------------------------------------
mods_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/ModsScreen.kt"
mods = mods_screen.read_text(encoding="utf-8")

required_imports = [
    "import android.app.DownloadManager",
    "import android.content.Context",
    "import android.content.Intent",
    "import android.os.Environment",
    "import android.webkit.CookieManager",
    "import android.webkit.WebChromeClient",
    "import android.webkit.WebResourceRequest",
    "import android.webkit.WebSettings",
    "import android.webkit.WebView",
    "import android.webkit.WebViewClient",
    "import android.webkit.URLUtil",
    "import androidx.compose.ui.viewinterop.AndroidView",
    "import androidx.compose.ui.window.Dialog",
    "import androidx.compose.ui.window.DialogProperties",
]
for import_line in required_imports:
    if import_line not in mods:
        anchor = "import androidx.compose.material3.*"
        if anchor not in mods:
            raise SystemExit("ModsScreen import anchor missing while adding online CurseForge.")
        mods = mods.replace(anchor, anchor + "\n" + import_line, 1)
mods_screen.write_text(mods, encoding="utf-8")

once(mods_screen,
    "    var showKeyDialog by remember { mutableStateOf(false) }\n    var keyProblem by remember { mutableStateOf(false) }",
    "    var showKeyDialog by remember { mutableStateOf(false) }\n    var showCurseForgeSite by remember { mutableStateOf(false) }\n    var keyProblem by remember { mutableStateOf(false) }",
    "CurseForge website state")

once(mods_screen,
    """            if (mainMode == "browse") {
                performSearch(1)
            }""",
    """            if (mainMode == "browse" && !(activeType == "mods" && !rustInstance && browseSource == NuxModManager.SOURCE_CURSEFORGE)) {
                performSearch(1)
            }""",
    "skip API search when CurseForge website is selected")

old_source_click = """                        if (src != browseSource) {
                            if (src == NuxModManager.SOURCE_CURSEFORGE && !CurseForgeApi.isConfigured()) {
                                // Belum ada kunci API: minta pengguna mengisinya dulu
                                showKeyDialog = true
                            } else {
                                browseSource = src
                                selectedCategory = "Semua"
                                selectedSort = "relevance"
                                currentPage = 1
                            }
                        }"""
new_source_click = """                        if (src != browseSource) {
                            if (src == NuxModManager.SOURCE_CURSEFORGE && activeType != "mods" && !CurseForgeApi.isConfigured()) {
                                // Other addon types still use the API flow. The Mods tab opens the public website.
                                showKeyDialog = true
                            } else {
                                browseSource = src
                                selectedCategory = "Semua"
                                selectedSort = "relevance"
                                currentPage = 1
                                keyProblem = false
                                showCurseForgeSite = src == NuxModManager.SOURCE_CURSEFORGE && activeType == "mods"
                            }
                        }"""
once(mods_screen, old_source_click, new_source_click, "open official CurseForge website")

mods = mods_screen.read_text(encoding="utf-8")
site_dialog_anchor = "    // --- KUNCI API CURSEFORGE ---"
site_dialog = """    // Public CurseForge website is embedded in the Mods tab; no API key is needed.
    if (showCurseForgeSite && mainMode == "browse" && activeType == "mods" && !rustInstance) {
        CurseForgeWebsiteDialog(
            onDismiss = {
                showCurseForgeSite = false
                browseSource = NuxModManager.SOURCE_MODRINTH
                keyProblem = false
            }
        )
    }

"""
if mods.count(site_dialog_anchor) != 1:
    raise SystemExit("CurseForge key dialog insertion anchor mismatch.")
mods_screen.write_text(mods.replace(site_dialog_anchor, site_dialog + site_dialog_anchor, 1), encoding="utf-8")

website_composable = r'''

@Composable
private fun CurseForgeWebsiteDialog(onDismiss: () -> Unit) {
    val context = LocalContext.current
    var pageProgress by remember { mutableIntStateOf(0) }
    var pageFailed by remember { mutableStateOf(false) }
    val startUrl = "https://www.curseforge.com/minecraft/search?class=mc-mods&page=1&pageSize=50"

    val browser = remember(context) {
        WebView(context).apply {
            setBackgroundColor(android.graphics.Color.rgb(8, 9, 11))
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.loadsImagesAutomatically = true
            settings.cacheMode = WebSettings.LOAD_DEFAULT
            settings.useWideViewPort = true
            settings.loadWithOverviewMode = true
            settings.setSupportZoom(true)
            settings.builtInZoomControls = true
            settings.displayZoomControls = false
            settings.allowFileAccess = false
            settings.allowContentAccess = true
            settings.mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
            settings.javaScriptCanOpenWindowsAutomatically = true
            settings.setSupportMultipleWindows(false)
            CookieManager.getInstance().setAcceptCookie(true)
            CookieManager.getInstance().setAcceptThirdPartyCookies(this, true)

            webChromeClient = object : WebChromeClient() {
                override fun onProgressChanged(view: WebView?, newProgress: Int) {
                    pageProgress = newProgress.coerceIn(0, 100)
                    if (newProgress >= 100) pageFailed = false
                }
            }

            webViewClient = object : WebViewClient() {
                override fun shouldOverrideUrlLoading(view: WebView?, request: WebResourceRequest): Boolean {
                    val scheme = request.url.scheme?.lowercase()
                    if (scheme == "http" || scheme == "https") return false
                    if (scheme == "intent") {
                        runCatching {
                            val intent = Intent.parseUri(request.url.toString(), Intent.URI_INTENT_SCHEME)
                            if (intent.resolveActivity(context.packageManager) != null) context.startActivity(intent)
                        }
                    }
                    return true
                }

                override fun onPageStarted(view: WebView?, url: String?, favicon: android.graphics.Bitmap?) {
                    pageFailed = false
                    pageProgress = 0
                }

                override fun onReceivedError(
                    view: WebView?,
                    request: WebResourceRequest?,
                    error: android.webkit.WebResourceError?
                ) {
                    if (request?.isForMainFrame == true) pageFailed = true
                }
            }

            setDownloadListener { url, userAgent, contentDisposition, mimeType, _ ->
                val downloadManager = context.getSystemService(Context.DOWNLOAD_SERVICE) as? DownloadManager
                if (downloadManager == null) {
                    android.widget.Toast.makeText(context, "Не удалось запустить загрузчик Android.", Toast.LENGTH_LONG).show()
                } else {
                    val guessedName = URLUtil.guessFileName(url, contentDisposition, mimeType)
                    val safeName = guessedName
                        .replace(Regex("[^A-Za-z0-9._ -]"), "_")
                        .take(140)
                        .ifBlank { "curseforge-download.jar" }
                    runCatching {
                        val request = DownloadManager.Request(Uri.parse(url)).apply {
                            setMimeType(mimeType.ifBlank { "application/octet-stream" })
                            addRequestHeader("User-Agent", userAgent)
                            CookieManager.getInstance().getCookie(url)
                                ?.takeIf { it.isNotBlank() }
                                ?.let { addRequestHeader("Cookie", it) }
                            setTitle(safeName)
                            setDescription("Загрузка из CurseForge")
                            setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                            setAllowedOverMetered(true)
                            setAllowedOverRoaming(false)
                            setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, safeName)
                        }
                        downloadManager.enqueue(request)
                    }.onSuccess {
                        android.widget.Toast.makeText(context, "Загрузка добавлена: " + safeName, Toast.LENGTH_LONG).show()
                    }.onFailure {
                        android.widget.Toast.makeText(context, "Не удалось начать загрузку.", Toast.LENGTH_LONG).show()
                    }
                }
            }
        }
    }

    DisposableEffect(browser) {
        onDispose {
            runCatching { browser.stopLoading() }
            runCatching { browser.webChromeClient = null }
            runCatching { browser.webViewClient = WebViewClient() }
            runCatching { browser.destroy() }
        }
    }

    LaunchedEffect(browser) {
        browser.loadUrl(startUrl)
    }

    Dialog(
        onDismissRequest = onDismiss,
        properties = DialogProperties(
            usePlatformDefaultWidth = false,
            dismissOnClickOutside = false,
            dismissOnBackPress = true
        )
    ) {
        Surface(
            modifier = Modifier.fillMaxSize(),
            color = Color(0xFF08090B),
            shape = RoundedCornerShape(0.dp)
        ) {
            Column(modifier = Modifier.fillMaxSize()) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .background(Color(0xFF111318))
                        .padding(horizontal = 10.dp, vertical = 7.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    TextButton(onClick = onDismiss) {
                        Text("Назад", color = Color.White, fontWeight = FontWeight.Bold)
                    }
                    Column(modifier = Modifier.weight(1f)) {
                        Text("CURSEFORGE", color = Color.White, fontWeight = FontWeight.Black, fontSize = 14.sp)
                        Text(
                            "Официальный онлайн-каталог Minecraft",
                            color = Color(0xFF9BA2AD),
                            fontSize = 10.sp,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                    TextButton(onClick = { pageFailed = false; browser.reload() }) {
                        Text("Обновить", color = Color.White, fontWeight = FontWeight.SemiBold)
                    }
                    TextButton(onClick = {
                        runCatching {
                            context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(browser.url)))
                        }.onFailure {
                            android.widget.Toast.makeText(context, "Не удалось открыть браузер.", Toast.LENGTH_SHORT).show()
                        }
                    }) {
                        Text("Браузер", color = Color.White, fontWeight = FontWeight.SemiBold)
                    }
                }

                if (pageProgress in 0..99) {
                    LinearProgressIndicator(
                        progress = { pageProgress / 100f },
                        modifier = Modifier.fillMaxWidth().height(2.dp),
                        color = Color.White,
                        trackColor = Color(0xFF282C33)
                    )
                }

                Box(modifier = Modifier.weight(1f).fillMaxWidth()) {
                    AndroidView(
                        factory = { browser },
                        modifier = Modifier.fillMaxSize()
                    )
                    if (pageFailed) {
                        Column(
                            modifier = Modifier
                                .align(Alignment.Center)
                                .padding(24.dp)
                                .clip(RoundedCornerShape(16.dp))
                                .background(Color(0xF014171D))
                                .padding(20.dp),
                            horizontalAlignment = Alignment.CenterHorizontally
                        ) {
                            Text("Не удалось загрузить CurseForge", color = Color.White, fontWeight = FontWeight.Bold)
                            Spacer(modifier = Modifier.height(7.dp))
                            Text(
                                "Проверь подключение к интернету и попробуй ещё раз.",
                                color = Color(0xFFB7BEC8),
                                fontSize = 12.sp
                            )
                            Spacer(modifier = Modifier.height(12.dp))
                            TextButton(onClick = { pageFailed = false; browser.reload() }) {
                                Text("Повторить", color = Color.White, fontWeight = FontWeight.Bold)
                            }
                        }
                    }
                }
            }
        }
    }
}

'''

if "private fun CurseForgeWebsiteDialog" in mods_screen.read_text(encoding="utf-8"):
    raise SystemExit("CurseForge website composable already exists; refusing duplicate injection.")
with mods_screen.open("a", encoding="utf-8") as mods_file:
    mods_file.write("\n\n" + website_composable + "\n")
print("BL-Client 0.8.9 CurseForge website injected.")
