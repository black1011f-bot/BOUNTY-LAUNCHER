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

# Splash must not load a JPG/drawable. This prevents the TY.jpg painterResource crash.
splash = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/BLLaunchExperience.kt"
s = splash.read_text(encoding="utf-8")
if any(x in s for x in ("painterResource", "bl_loading_background", "TY.jpg")):
    raise SystemExit("Unsafe splash image reference remains.")

# The startup/splash composables must never depend on an external image resource.
# Scan the assembled app sources too, so another intro implementation cannot reintroduce TY.jpg.
unsafe_splash_refs = []
for source in APP.rglob("*.kt"):
    try:
        source_text = source.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        continue
    if "TY.jpg" in source_text or "bl_loading_background" in source_text:
        unsafe_splash_refs.append(str(source.relative_to(APP)))
if unsafe_splash_refs:
    raise SystemExit("Unsafe startup image references found: " + ", ".join(unsafe_splash_refs))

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
