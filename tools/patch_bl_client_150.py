#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.48 TEST: fix HUD input/layout, shared settings, navigation, cape import and download exit."""
from pathlib import Path
import base64
import os
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"

if os.environ.get("GITHUB_REF_NAME", "") != "bl-client-1.0.44-mineutils-test":
    raise SystemExit("Refusing to apply BOUNTY CLIENT 1.0.48 outside the isolated test branch.")

version_file = ROOT / "BL_CLIENT_VERSION"
current_version = version_file.read_text(encoding="utf-8").strip()
if current_version != "1.0.47":
    raise SystemExit("Expected BL_CLIENT_VERSION 1.0.47 before patch 1.0.48, got " + repr(current_version))

def read(rel: str) -> str:
    path = JAVA / rel
    if not path.is_file():
        raise SystemExit("Required Android source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, data: str) -> None:
    path = JAVA / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding="utf-8")

def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(label + ": expected exactly one anchor, found " + str(count))
    return source.replace(old, new, 1)

def ensure_import(source: str, import_name: str) -> str:
    row = "import " + import_name
    if row in source:
        return source
    package_end = source.find("\n")
    if package_end < 0:
        raise SystemExit("Package declaration missing while adding " + row)
    return source[:package_end + 1] + "\n" + row + "\n" + source[package_end + 1:]

# 1) Install the updated shared BL source files after the existing 1.0.42–1.0.47 patch chain.
for source_rel, target_rel in (
    ("BL-CLIENT-ANDROID/BLFeaturePrefs.kt", "core/settings/BLFeaturePrefs.kt"),
    ("BL-CLIENT-ANDROID/BLFeaturesScreen.kt", "ui/screens/BLFeaturesScreen.kt"),
    ("BL-CLIENT-ANDROID/BLFeaturesOverlay.kt", "ui/control/BLFeaturesOverlay.kt"),
    ("BL-CLIENT-ANDROID/BLCpuMonitorOverlay.kt", "ui/control/BLCpuMonitorOverlay.kt"),
    ("BL-CLIENT-ANDROID/BLGraphicsPrefs.kt", "core/settings/BLGraphicsPrefs.kt"),
    ("BL-CLIENT-ANDROID/BLFpsSettingsScreen.kt", "ui/screens/BLFpsSettingsScreen.kt"),
    ("BL-CLIENT-ANDROID/BLGraphicsSettingsScreen.kt", "ui/screens/BLGraphicsSettingsScreen.kt"),
):
    source = ROOT / source_rel
    if not source.is_file():
        raise SystemExit("Updated BOUNTY source is missing: " + source_rel)
    target = JAVA / target_rel
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

# 2) Keystrokes: collect real external-keyboard events before any early return.
game = read("GameActivity.kt")
game = ensure_import(game, "com.israadev.nuxlauncher.ui.control.BLFeaturesTelemetry")
old_hook = "        BLFeaturesTelemetry.onKeyEvent(event, isPhysicalKeyboardKey(event))\n"
if old_hook in game:
    game = once(game, old_hook, "", "old Keystrokes telemetry hook")
hook = """        BLFeaturesTelemetry.onKeyEvent(
            event,
            isKeyboardDevice(event) &&
                (event.flags and KeyEvent.FLAG_SOFT_KEYBOARD) == 0 &&
                !isSystemHardwareKey(event.keyCode)
        )
"""
dispatch_anchor = "    override fun dispatchKeyEvent(event: KeyEvent): Boolean {\n"
if "isKeyboardDevice(event) &&" not in game:
    game = once(game, dispatch_anchor, dispatch_anchor + hook, "early physical-keyboard HUD capture")
elif hook not in game:
    raise SystemExit("Found a partial/unknown Keystrokes HUD hook; refusing to duplicate it.")
stop_anchor = "        ScreenRecorder.hold(ScreenRecorder.Hold.SCREEN)\n"
clear_hook = "        BLFeaturesTelemetry.clearPressedKeys()\n"
if clear_hook not in game:
    game = once(game, stop_anchor, clear_hook + stop_anchor, "clear stuck key highlights on game stop")
write("GameActivity.kt", game)

# 3) Replace the old gear/eye control with a clearly named BL button plus the visibility toggle.
control = read("ui/control/ControlOverlay.kt")
menu_start = control.find("@Composable\nprivate fun MenuPillButton(")
menu_end = control.find("\n/** Tombol sistem berbentuk ikon", menu_start)
if menu_start < 0 or menu_end < 0:
    raise SystemExit("MenuPillButton function boundaries are missing.")
menu_fn = r'''@Composable
private fun MenuPillButton(
    btn: CustomControlButton,
    modifier: Modifier,
    uiHidden: Boolean,
    onMenu: () -> Unit,
    onToggleUi: () -> Unit
) {
    var pressedSide by remember { mutableIntStateOf(0) }
    val openMenu by rememberUpdatedState(onMenu)
    val toggleUi by rememberUpdatedState(onToggleUi)

    Box(
        modifier = modifier
            .size(width = btn.shownWidthDp().dp, height = btn.heightDp.dp)
            .drawBehind {
                val radius = 8.dp.toPx()
                drawRoundRect(
                    color = Color(0xFF141414),
                    cornerRadius = androidx.compose.ui.geometry.CornerRadius(radius, radius)
                )
                if (pressedSide == 1) {
                    drawRoundRect(
                        color = Color.White.copy(alpha = 0.13f),
                        cornerRadius = androidx.compose.ui.geometry.CornerRadius(radius, radius)
                    )
                } else if (pressedSide == 2) {
                    drawRoundRect(
                        color = Color.White.copy(alpha = 0.13f),
                        topLeft = Offset(size.width / 2f, 0f),
                        size = androidx.compose.ui.geometry.Size(size.width / 2f, size.height),
                        cornerRadius = androidx.compose.ui.geometry.CornerRadius(radius, radius)
                    )
                }
                drawLine(
                    color = Color(0xFFBDBDBD).copy(alpha = 0.42f),
                    start = Offset(size.width / 2f, 4.dp.toPx()),
                    end = Offset(size.width / 2f, size.height - 4.dp.toPx()),
                    strokeWidth = 1.dp.toPx()
                )
                drawIntoCanvas { canvas ->
                    val labelPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                        color = Color.White.toArgb()
                        textAlign = Paint.Align.CENTER
                        textSize = 10.dp.toPx()
                        typeface = Typeface.create("sans-serif-black", Typeface.BOLD)
                    }
                    canvas.nativeCanvas.drawText("BL", size.width * 0.25f, size.height * 0.64f, labelPaint)
                    labelPaint.textSize = 13.dp.toPx()
                    canvas.nativeCanvas.drawText(
                        if (uiHidden) "◉" else "◎",
                        size.width * 0.75f,
                        size.height * 0.66f,
                        labelPaint
                    )
                }
            }
            .pointerInput(Unit) {
                detectTapGestures(
                    onPress = { at ->
                        pressedSide = if (at.x < size.width / 2f) 1 else 2
                        tryAwaitRelease()
                        pressedSide = 0
                    },
                    onTap = { at -> if (at.x < size.width / 2f) openMenu() else toggleUi() }
                )
            }
    )
}
'''
control = control[:menu_start] + menu_fn + control[menu_end:]

# The CPU monitor replaces the legacy one-line FPS text in the same draggable system HUD slot.
fps_text_anchor = "FpsText(btn, place, fpsMode == FpsMode.PINNED, fps, perfText, perfWarn, onFpsClick)"
fps_monitor_call = "BLCpuMonitorOverlay(fps = fps(), modifier = place, onOpenMenu = onOpenMenu)"
if fps_text_anchor in control:
    control = once(control, fps_text_anchor, fps_monitor_call, "movable CPU performance monitor integration")
elif fps_monitor_call not in control:
    raise SystemExit("Could not locate the movable system FPS HUD slot.")
control = once(
    control,
    "private const val FPS_HUD_MIN_WIDTH_DP = 156",
    "private const val FPS_HUD_MIN_WIDTH_DP = 226",
    "CPU panel draggable width"
)
control = once(
    control,
    "private const val FPS_HUD_MIN_HEIGHT_DP = 26",
    "private const val FPS_HUD_MIN_HEIGHT_DP = 58",
    "CPU panel draggable height"
)
write("ui/control/ControlOverlay.kt", control)

# 4) The CPU monitor is one movable system HUD button in Custom GUI Editor; BL opens the menu separately.
cpu = read("ui/control/BLCpuMonitorOverlay.kt")
if ' "MENU"' in cpu or '"MENU", color = Color(0xFF050505)' in cpu:
    raise SystemExit("CPU monitor MENU control unexpectedly remains after copying the corrected source.")
if ".clickable(onClick = onOpenMenu)" in cpu:
    raise SystemExit("CPU monitor title still opens the BL menu; remove this duplicate navigation path.")

# 5) Launcher sections use the shared hamburger menu. Back actions no longer create a second navigation system.
dashboard = read("ui/screens/DashboardScreen.kt")
dashboard = ensure_import(dashboard, "android.app.Activity")
dashboard = ensure_import(dashboard, "androidx.compose.ui.zIndex")
dashboard = ensure_import(dashboard, "com.israadev.nuxlauncher.core.download.DownloadKeepAliveService")
back_anchor = """    BackHandler(enabled = currentTab != "home") {
        currentTab = when (currentTab) {
            "gui_editor" -> "settings"
            "mods" -> modsBackTab
            else -> "home"
        }
    }
"""
back_replacement = back_anchor + """
    // Back from the active download dialog means a deliberate exit: cancel that install.
    // Swiping the app from Recents does not call this handler; background downloads remain alive.
    BackHandler(enabled = currentTab == "home" && InstallSession.active) {
        InstallSession.cancel()
        DownloadKeepAliveService.stop(context.applicationContext)
        (context as? Activity)?.finish()
    }
"""
dashboard = once(dashboard, back_anchor, back_replacement, "explicit exit cancels active download")
nav_block = """            // Section navigation is a shared hamburger, replacing per-screen Back buttons.
            if (currentTab != "home") {
                BLNavigationMenu(
                    currentTab = currentTab,
                    modifier = Modifier.align(Alignment.TopEnd)
                        .padding(top = 10.dp, end = rightInset + 14.dp)
                        .zIndex(30f),
                    onNavigate = { tab ->
                        if (tab == "mods") {
                            modsInitialType = "mods"
                            modsBackTab = "home"
                        }
                        currentTab = tab
                    },
                    onOpenAbout = { showAboutDialog = true }
                )
            }

"""
nav_match = re.search(r'(?m)^\s*// Beberapa partikel efek di atas UI.*$', dashboard)
if nav_match is None:
    raise SystemExit("Could not locate shared hamburger insertion point in DashboardScreen.")
if "Section navigation is a shared hamburger" not in dashboard:
    dashboard = dashboard[:nav_match.start()] + nav_block + dashboard[nav_match.start():]
# The GUI layout editor has its own outer branch in DashboardScreen; add the same hamburger there.
gui_route = """    if (currentTab == "gui_editor") {
        CustomGuiEditorScreen(
            onNavigateBack = { currentTab = "settings" },
            modifier = Modifier.fillMaxSize()
        )
    } else {"""
gui_replacement = """    if (currentTab == "gui_editor") {
        val (_, editorRightInset) = rememberCameraSideInsets()
        Box(Modifier.fillMaxSize()) {
            CustomGuiEditorScreen(
                onNavigateBack = { currentTab = "settings" },
                modifier = Modifier.fillMaxSize()
            )
            BLNavigationMenu(
                currentTab = currentTab,
                modifier = Modifier.align(Alignment.TopEnd)
                    .padding(top = 10.dp, end = editorRightInset + 14.dp)
                    .zIndex(30f),
                onNavigate = { tab -> currentTab = tab },
                onOpenAbout = { showAboutDialog = true }
            )
        }
    } else {"""
dashboard = once(dashboard, gui_route, gui_replacement, "GUI editor hamburger navigation")
write("ui/screens/DashboardScreen.kt", dashboard)

# In the launcher GUI editor, remove the old Back pill; keep the in-game Done button.
editor = read("ui/screens/CustomGuiEditorScreen.kt")
editor_marker = "// Top-Left: Kembali / Selesai In-Game Button"
editor_start = editor.find("            Box(", editor.find(editor_marker))
editor_close = editor.find("\n            }\n        }", editor_start)
if editor_start < 0 or editor_close < 0:
    raise SystemExit("GUI editor back-button bounds are missing.")
editor_block = editor[editor_start:editor_close + len("\n            }")]
if "onNavigateBack()" not in editor_block:
    raise SystemExit("GUI editor Back button anchor did not match expected behavior.")
if "if (isIngame) {\n" + editor_block not in editor:
    editor = editor[:editor_start] + "            if (isIngame) {\n" + editor_block + "\n            }" + editor[editor_close + len("\n            }"):]
write("ui/screens/CustomGuiEditorScreen.kt", editor)

# 6) Custom cape/photo import: accept normal images, crop/scale to the Minecraft 2:1 cape canvas,
# validate the temporary file, and only then replace the user's previous cape.
wardrobe = read("ui/dialogs/NuxWardrobeDialog.kt")
wardrobe = wardrobe.replace('capePickerLauncher.launch("image/png")', 'capePickerLauncher.launch("image/*")')
wardrobe = wardrobe.replace(
    'text = "PILIH FILE CAPE KUSTOM (.PNG)",',
    'text = "ВЫБРАТЬ ФОТО ДЛЯ ПЛАЩА",'
)
write("ui/dialogs/NuxWardrobeDialog.kt", wardrobe)

skin_utils = read("core/skin/SkinUtils.kt")
cape_start = skin_utils.find("    suspend fun importCapeFromUri(")
cape_end = skin_utils.find("\n    fun createPresetCape(", cape_start)
if cape_start < 0 or cape_end < 0:
    raise SystemExit("Cape import function boundaries are missing.")
cape_fn = r'''    suspend fun importCapeFromUri(context: Context, accountId: String, uri: Uri): Result<File> = withContext(Dispatchers.IO) {
        runCatching {
            val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
            val boundsStream = context.contentResolver.openInputStream(uri)
                ?: throw IOException("Не удалось открыть выбранное изображение.")
            boundsStream.use { BitmapFactory.decodeStream(it, null, bounds) }
            if (bounds.outWidth <= 0 || bounds.outHeight <= 0 ||
                bounds.outWidth > 12000 || bounds.outHeight > 12000
            ) {
                throw IOException("Изображение повреждено или имеет неподдерживаемый размер.")
            }

            val sample = maxOf(1, maxOf(bounds.outWidth / 2048, bounds.outHeight / 2048))
            val options = BitmapFactory.Options().apply { inSampleSize = sample }
            val source = context.contentResolver.openInputStream(uri)?.use {
                BitmapFactory.decodeStream(it, null, options)
            } ?: throw IOException("Не удалось декодировать выбранное изображение.")

            var cropped: Bitmap? = null
            var output: Bitmap? = null
            try {
                // A custom photo is converted into the standard 64x32 Minecraft cape texture.
                val sourceRatio = source.width.toFloat() / source.height.coerceAtLeast(1)
                val cropWidth: Int
                val cropHeight: Int
                if (sourceRatio > 2f) {
                    cropHeight = source.height
                    cropWidth = (source.height * 2f).toInt().coerceIn(1, source.width)
                } else {
                    cropWidth = source.width
                    cropHeight = (source.width / 2f).toInt().coerceIn(1, source.height)
                }
                val left = ((source.width - cropWidth) / 2).coerceAtLeast(0)
                val top = ((source.height - cropHeight) / 2).coerceAtLeast(0)
                cropped = Bitmap.createBitmap(source, left, top, cropWidth, cropHeight)
                output = Bitmap.createBitmap(64, 32, Bitmap.Config.ARGB_8888)
                val canvas = Canvas(output!!)
                val paint = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG)
                canvas.drawBitmap(cropped!!, null, Rect(0, 0, 64, 32), paint)

                val targetFile = getCapeFileForAccount(context, accountId)
                val tempFile = File(targetFile.parentFile, targetFile.nameWithoutExtension + ".import.tmp")
                targetFile.parentFile?.let { if (!it.exists() && !it.mkdirs()) throw IOException("Не удалось создать папку плащей.") }
                FileOutputStream(tempFile).use { stream ->
                    if (!output!!.compress(Bitmap.CompressFormat.PNG, 100, stream)) {
                        throw IOException("Не удалось сохранить изображение плаща.")
                    }
                    stream.fd.sync()
                }
                if (!validateCapeFile(tempFile)) {
                    tempFile.delete()
                    throw IOException("Не удалось подготовить текстуру плаща 64×32.")
                }
                if (targetFile.exists() && !targetFile.delete()) {
                    tempFile.delete()
                    throw IOException("Не удалось заменить предыдущий плащ.")
                }
                if (!tempFile.renameTo(targetFile)) {
                    tempFile.copyTo(targetFile, overwrite = true)
                    tempFile.delete()
                }
                capeRevisionState.update { it + 1 }
                targetFile
            } finally {
                if (output != null && !output!!.isRecycled) output!!.recycle()
                if (cropped != null && cropped !== source && !cropped!!.isRecycled) cropped!!.recycle()
                if (!source.isRecycled) source.recycle()
            }
        }
    }
'''
skin_utils = skin_utils[:cape_start] + cape_fn + skin_utils[cape_end:]
write("core/skin/SkinUtils.kt", skin_utils)

# 7) Download dialog: Back cancels the real install instead of merely hiding a modal while work continues.
download_dialog = read("ui/dialogs/NuxDownloadProgressDialog.kt")
if "androidx.activity.compose.BackHandler(enabled = true) { }" in download_dialog:
    download_dialog = once(
        download_dialog,
        "androidx.activity.compose.BackHandler(enabled = true) { }",
        "androidx.activity.compose.BackHandler(enabled = true) { onCancel() }",
        "download dialog back cancellation"
    )
elif "BackHandler(enabled = true) { onCancel() }" not in download_dialog:
    raise SystemExit("Download dialog BackHandler anchor was not found.")
download_dialog = download_dialog.replace('"BOUNTY CLIENT"', '"BL-CLIENT"')
# Derive remaining size from the current real download stage when the downloader reports X / Y MB.
if "val remainingStageText" not in download_dialog:
    download_dialog = once(
        download_dialog,
        "    val percent = (fraction * 100f).toInt()\n",
        """    val percent = (fraction * 100f).toInt()
    val remainingStageText = Regex("([0-9]+(?:[.,][0-9]+)?)\\\\s*/\\\\s*([0-9]+(?:[.,][0-9]+)?)\\\\s*(?:MB|МБ)", RegexOption.IGNORE_CASE).find(message)?.let { match ->
        val done = match.groupValues[1].replace(',', '.').toDoubleOrNull() ?: 0.0
        val total = match.groupValues[2].replace(',', '.').toDoubleOrNull() ?: 0.0
        val left = (total - done).coerceAtLeast(0.0)
        "ОСТАЛОСЬ: " + String.format(java.util.Locale.US, "%.1f МБ", left)
    }
""",
        "download remaining-size calculation"
    )
    linear = """                LinearProgressIndicator(
                    progress = { fraction },"""
    if linear not in download_dialog:
        raise SystemExit("Download progress bar anchor not found.")
    # Add a factual remaining-size line only when the downloader exposes stage byte totals.
    before = """                LinearProgressIndicator(
                    progress = { fraction },"""
    idx = download_dialog.find(before)
    # Insert it before the progress bar so the content remains visible on compact landscape displays.
    download_dialog = download_dialog[:idx] + """                if (remainingStageText != null) {
                    Text(remainingStageText, color = Color.White.copy(alpha = 0.72f), fontSize = 10.sp, fontWeight = FontWeight.Bold)
                }
""" + download_dialog[idx:]
write("ui/dialogs/NuxDownloadProgressDialog.kt", download_dialog)

# 8) App identity and version: side-by-side TEST app, distinct label and user-supplied red/black icon.
gradle_path = APP / "build.gradle.kts"
gradle = gradle_path.read_text(encoding="utf-8")
prod_id = 'applicationId = "com.bountygaming.blclient"'
test_id = 'applicationId = "com.bountygaming.blclient.test"'
if prod_id in gradle:
    gradle = once(gradle, prod_id, test_id, "isolated test application ID")
if test_id not in gradle:
    raise SystemExit("Isolated BOUNTY CLIENT TEST applicationId is missing.")
gradle, changed = re.subn(r"(?m)^(\s*versionCode\s*=\s*)1000047\s*$", r"\g<1>1000048", gradle)
if changed == 0 and "versionCode = 1000048" not in gradle:
    raise SystemExit("Could not bump test versionCode to 1000048.")
gradle = gradle.replace('?: "1.0.47"', '?: "1.0.48"')
if '?: "1.0.48"' not in gradle:
    raise SystemExit("Could not set test versionName fallback to 1.0.48.")
gradle_path.write_text(gradle, encoding="utf-8")

strings_path = APP / "src/main/res/values/strings.xml"
strings = strings_path.read_text(encoding="utf-8")
strings = re.sub(
    r'(<string\s+name="app_name">).*?(</string>)',
    r'\g<1>BL-CLIENT TEST 1.0.48\g<2>',
    strings,
    count=1
)
if "BL-CLIENT TEST 1.0.48" not in strings:
    raise SystemExit("Could not update Android test application label.")
strings_path.write_text(strings, encoding="utf-8")

icon_b64 = ROOT / "BL-CLIENT-ANDROID/assets/bl_client_test_icon.webp.b64"
if not icon_b64.is_file():
    raise SystemExit("User-provided BL-CLIENT TEST icon source is missing.")
icon_data = base64.b64decode(icon_b64.read_text(encoding="ascii").strip(), validate=True)
if len(icon_data) < 4000 or not icon_data.startswith(b"RIFF") or icon_data[8:12] != b"WEBP":
    raise SystemExit("The provided test icon is not a valid WebP asset.")
icon_dir = APP / "src/main/res/mipmap-nodpi"
icon_dir.mkdir(parents=True, exist_ok=True)
(icon_dir / "bl_client_launcher_icon.webp").write_bytes(icon_data)

manifest_path = APP / "src/main/AndroidManifest.xml"
manifest = manifest_path.read_text(encoding="utf-8")
app_start = manifest.find("<application")
app_end = manifest.find(">", app_start)
if app_start < 0 or app_end < 0:
    raise SystemExit("Android application manifest block is missing.")
app_tag = manifest[app_start:app_end + 1]
app_tag = app_tag.replace('android:icon="@mipmap/ic_launcher"', 'android:icon="@mipmap/bl_client_launcher_icon"')
app_tag = app_tag.replace('android:roundIcon="@mipmap/ic_launcher_round"', 'android:roundIcon="@mipmap/bl_client_launcher_icon"')
if 'android:icon="@mipmap/bl_client_launcher_icon"' not in app_tag:
    raise SystemExit("Could not install the new BOUNTY CLIENT TEST launcher icon.")
manifest = manifest[:app_start] + app_tag + manifest[app_end + 1:]
# Keep a visible service even after the launcher task is swiped from Recents.
service_anchor = """        <service
            android:name=".core.download.DownloadKeepAliveService"
            android:exported="false"
            android:foregroundServiceType="dataSync" />"""
service_replacement = """        <service
            android:name=".core.download.DownloadKeepAliveService"
            android:exported="false"
            android:stopWithTask="false"
            android:foregroundServiceType="dataSync" />"""
if service_anchor in manifest:
    manifest = once(manifest, service_anchor, service_replacement, "background download Recents persistence")
elif service_replacement not in manifest:
    raise SystemExit("Download service manifest declaration was not found.")
manifest_path.write_text(manifest, encoding="utf-8")

version_file.write_text("1.0.48\n", encoding="utf-8")

# 9) Strict structural checks: fail the test build rather than package a partially integrated fix.
checks = (
    (read("ui/control/BLFeaturesOverlay.kt"), (
        "prefs.cpsXPercent", "prefs.keysXPercent", "prefs.networkXPercent",
        "FeatureKeyCap(\"SPACE\"", "BLFeaturesTelemetry.pressedKeys"
    )),
    (read("ui/control/BLCpuMonitorOverlay.kt"), ('"CPU"', '"TEMP"', '"APP RAM')),
    (read("ui/control/ControlOverlay.kt"), ('drawText("BL"', "openMenu()", "toggleUi()")),
    (read("GameActivity.kt"), (
        "isKeyboardDevice(event) &&", "BLFeaturesTelemetry.clearPressedKeys()",
        "BLFeaturesTelemetry.onKeyEvent("
    )),
    (read("ui/screens/DashboardScreen.kt"), (
        "BLNavigationMenu(", "InstallSession.cancel()", "DownloadKeepAliveService.stop("
    )),
    (read("core/skin/SkinUtils.kt"), (
        "Bitmap.createBitmap(64, 32", "validateCapeFile(tempFile)", "capeRevisionState.update"
    )),
    (read("ui/dialogs/NuxDownloadProgressDialog.kt"), (
        "BackHandler(enabled = true) { onCancel() }", '"BL-CLIENT"', "remainingStageText"
    )),
)
for source, tokens in checks:
    for token in tokens:
        if token not in source:
            raise SystemExit("BOUNTY CLIENT 1.0.48 verification failed; missing: " + token)

if "android:stopWithTask=\"false\"" not in manifest:
    raise SystemExit("Download service must remain alive after Recents swipe.")
if 'applicationId = "com.bountygaming.blclient.test"' not in gradle:
    raise SystemExit("The TEST package must remain isolated from the stable app.")
if "BL-CLIENT TEST 1.0.48" not in strings:
    raise SystemExit("The TEST app label is not unique.")

print("BOUNTY CLIENT 1.0.48 TEST: independent HUD positions, external-keyboard capture, BL menu pill, CPU menu removal, shared graphics/FPS flow, shared hamburger, photo-to-cape import, explicit download cancellation, Recents persistence, TEST identity and red user icon verified.")
, dashboard)
if nav_match is None:
    raise SystemExit("Could not locate shared hamburger insertion point in DashboardScreen.")
if "Section navigation is a shared hamburger" not in dashboard:
    dashboard = dashboard[:nav_match.start()] + nav_block + dashboard[nav_match.start():]

# The GUI layout editor has its own outer branch in DashboardScreen; add the same hamburger there.
gui_route = """    if (currentTab == "gui_editor") {
        CustomGuiEditorScreen(
            onNavigateBack = { currentTab = "settings" },
            modifier = Modifier.fillMaxSize()
        )
    } else {"""
gui_replacement = """    if (currentTab == "gui_editor") {
        val (_, editorRightInset) = rememberCameraSideInsets()
        Box(Modifier.fillMaxSize()) {
            CustomGuiEditorScreen(
                onNavigateBack = { currentTab = "settings" },
                modifier = Modifier.fillMaxSize()
            )
            BLNavigationMenu(
                currentTab = currentTab,
                modifier = Modifier.align(Alignment.TopEnd)
                    .padding(top = 10.dp, end = editorRightInset + 14.dp)
                    .zIndex(30f),
                onNavigate = { tab -> currentTab = tab },
                onOpenAbout = { showAboutDialog = true }
            )
        }
    } else {"""
dashboard = once(dashboard, gui_route, gui_replacement, "GUI editor hamburger navigation")
write("ui/screens/DashboardScreen.kt", dashboard)

# In the launcher GUI editor, remove the old Back pill; keep the in-game Done button.
editor = read("ui/screens/CustomGuiEditorScreen.kt")
editor_marker = "// Top-Left: Kembali / Selesai In-Game Button"
editor_start = editor.find("            Box(", editor.find(editor_marker))
editor_close = editor.find("\n            }\n        }", editor_start)
if editor_start < 0 or editor_close < 0:
    raise SystemExit("GUI editor back-button bounds are missing.")
editor_block = editor[editor_start:editor_close + len("\n            }")]
if "onNavigateBack()" not in editor_block:
    raise SystemExit("GUI editor Back button anchor did not match expected behavior.")
if "if (isIngame) {\n" + editor_block not in editor:
    editor = editor[:editor_start] + "            if (isIngame) {\n" + editor_block + "\n            }" + editor[editor_close + len("\n            }"):]
write("ui/screens/CustomGuiEditorScreen.kt", editor)

# 6) Custom cape/photo import: accept normal images, crop/scale to the Minecraft 2:1 cape canvas,
# validate the temporary file, and only then replace the user's previous cape.
wardrobe = read("ui/dialogs/NuxWardrobeDialog.kt")
wardrobe = wardrobe.replace('capePickerLauncher.launch("image/png")', 'capePickerLauncher.launch("image/*")')
wardrobe = wardrobe.replace(
    'text = "PILIH FILE CAPE KUSTOM (.PNG)",',
    'text = "ВЫБРАТЬ ФОТО ДЛЯ ПЛАЩА",'
)
write("ui/dialogs/NuxWardrobeDialog.kt", wardrobe)

skin_utils = read("core/skin/SkinUtils.kt")
cape_start = skin_utils.find("    suspend fun importCapeFromUri(")
cape_end = skin_utils.find("\n    fun createPresetCape(", cape_start)
if cape_start < 0 or cape_end < 0:
    raise SystemExit("Cape import function boundaries are missing.")
cape_fn = r'''    suspend fun importCapeFromUri(context: Context, accountId: String, uri: Uri): Result<File> = withContext(Dispatchers.IO) {
        runCatching {
            val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
            val boundsStream = context.contentResolver.openInputStream(uri)
                ?: throw IOException("Не удалось открыть выбранное изображение.")
            boundsStream.use { BitmapFactory.decodeStream(it, null, bounds) }
                bounds.outWidth > 12000 || bounds.outHeight > 12000
            ) {
                throw IOException("Изображение повреждено или имеет неподдерживаемый размер.")
            }

            val sample = maxOf(1, maxOf(bounds.outWidth / 2048, bounds.outHeight / 2048))
            val options = BitmapFactory.Options().apply { inSampleSize = sample }
            val source = context.contentResolver.openInputStream(uri)?.use {
                BitmapFactory.decodeStream(it, null, options)
            } ?: throw IOException("Не удалось декодировать выбранное изображение.")

            var cropped: Bitmap? = null
            var output: Bitmap? = null
            try {
                // A custom photo is converted into the standard 64x32 Minecraft cape texture.
                val sourceRatio = source.width.toFloat() / source.height.coerceAtLeast(1)
                val cropWidth: Int
                val cropHeight: Int
                if (sourceRatio > 2f) {
                    cropHeight = source.height
                    cropWidth = (source.height * 2f).toInt().coerceIn(1, source.width)
                } else {
                    cropWidth = source.width
                    cropHeight = (source.width / 2f).toInt().coerceIn(1, source.height)
                }
                val left = ((source.width - cropWidth) / 2).coerceAtLeast(0)
                val top = ((source.height - cropHeight) / 2).coerceAtLeast(0)
                cropped = Bitmap.createBitmap(source, left, top, cropWidth, cropHeight)
                output = Bitmap.createBitmap(64, 32, Bitmap.Config.ARGB_8888)
                val canvas = Canvas(output!!)
                val paint = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG)
                canvas.drawBitmap(cropped!!, null, Rect(0, 0, 64, 32), paint)

                val targetFile = getCapeFileForAccount(context, accountId)
                val tempFile = File(targetFile.parentFile, targetFile.nameWithoutExtension + ".import.tmp")
                targetFile.parentFile?.let { if (!it.exists() && !it.mkdirs()) throw IOException("Не удалось создать папку плащей.") }
                FileOutputStream(tempFile).use { stream ->
                    if (!output!!.compress(Bitmap.CompressFormat.PNG, 100, stream)) {
                        throw IOException("Не удалось сохранить изображение плаща.")
                    }
                    stream.fd.sync()
                }
                if (!validateCapeFile(tempFile)) {
                    tempFile.delete()
                    throw IOException("Не удалось подготовить текстуру плаща 64×32.")
                }
                if (targetFile.exists() && !targetFile.delete()) {
                    tempFile.delete()
                    throw IOException("Не удалось заменить предыдущий плащ.")
                }
                if (!tempFile.renameTo(targetFile)) {
                    tempFile.copyTo(targetFile, overwrite = true)
                    tempFile.delete()
                }
                capeRevisionState.update { it + 1 }
                targetFile
            } finally {
                if (output != null && !output!!.isRecycled) output!!.recycle()
                if (cropped != null && cropped !== source && !cropped!!.isRecycled) cropped!!.recycle()
                if (!source.isRecycled) source.recycle()
            }
        }
    }
'''
skin_utils = skin_utils[:cape_start] + cape_fn + skin_utils[cape_end:]
write("core/skin/SkinUtils.kt", skin_utils)

# 7) Download dialog: Back cancels the real install instead of merely hiding a modal while work continues.
download_dialog = read("ui/dialogs/NuxDownloadProgressDialog.kt")
if "androidx.activity.compose.BackHandler(enabled = true) { }" in download_dialog:
    download_dialog = once(
        download_dialog,
        "androidx.activity.compose.BackHandler(enabled = true) { }",
        "androidx.activity.compose.BackHandler(enabled = true) { onCancel() }",
        "download dialog back cancellation"
    )
elif "BackHandler(enabled = true) { onCancel() }" not in download_dialog:
    raise SystemExit("Download dialog BackHandler anchor was not found.")
download_dialog = download_dialog.replace('"BOUNTY CLIENT"', '"BL-CLIENT"')
# Derive remaining size from the current real download stage when the downloader reports X / Y MB.
if "val remainingStageText" not in download_dialog:
    download_dialog = once(
        download_dialog,
        "    val percent = (fraction * 100f).toInt()\n",
        """    val percent = (fraction * 100f).toInt()
    val remainingStageText = Regex("([0-9]+(?:[.,][0-9]+)?)\\\\s*/\\\\s*([0-9]+(?:[.,][0-9]+)?)\\\\s*(?:MB|МБ)", RegexOption.IGNORE_CASE).find(message)?.let { match ->
        val done = match.groupValues[1].replace(',', '.').toDoubleOrNull() ?: 0.0
        val total = match.groupValues[2].replace(',', '.').toDoubleOrNull() ?: 0.0
        val left = (total - done).coerceAtLeast(0.0)
        "ОСТАЛОСЬ: " + String.format(java.util.Locale.US, "%.1f МБ", left)
    }
""",
        "download remaining-size calculation"
    )
    linear = """                LinearProgressIndicator(
                    progress = { fraction },"""
    if linear not in download_dialog:
        raise SystemExit("Download progress bar anchor not found.")
    # Add a factual remaining-size line only when the downloader exposes stage byte totals.
    before = """                LinearProgressIndicator(
                    progress = { fraction },"""
    idx = download_dialog.find(before)
    # Insert it before the progress bar so the content remains visible on compact landscape displays.
    download_dialog = download_dialog[:idx] + """                if (remainingStageText != null) {
                    Text(remainingStageText, color = Color.White.copy(alpha = 0.72f), fontSize = 10.sp, fontWeight = FontWeight.Bold)
                }
""" + download_dialog[idx:]
write("ui/dialogs/NuxDownloadProgressDialog.kt", download_dialog)

# 8) App identity and version: side-by-side TEST app, distinct label and user-supplied red/black icon.
gradle_path = APP / "build.gradle.kts"
gradle = gradle_path.read_text(encoding="utf-8")
prod_id = 'applicationId = "com.bountygaming.blclient"'
test_id = 'applicationId = "com.bountygaming.blclient.test"'
if prod_id in gradle:
    gradle = once(gradle, prod_id, test_id, "isolated test application ID")
if test_id not in gradle:
    raise SystemExit("Isolated BOUNTY CLIENT TEST applicationId is missing.")
gradle, changed = re.subn(r"(?m)^(\s*versionCode\s*=\s*)1000047\s*$", r"\g<1>1000048", gradle)
if changed == 0 and "versionCode = 1000048" not in gradle:
    raise SystemExit("Could not bump test versionCode to 1000048.")
gradle = gradle.replace('?: "1.0.47"', '?: "1.0.48"')
if '?: "1.0.48"' not in gradle:
    raise SystemExit("Could not set test versionName fallback to 1.0.48.")
gradle_path.write_text(gradle, encoding="utf-8")

strings_path = APP / "src/main/res/values/strings.xml"
strings = strings_path.read_text(encoding="utf-8")
strings = re.sub(
    r'(<string\s+name="app_name">).*?(</string>)',
    r'\g<1>BL-CLIENT TEST 1.0.48\g<2>',
    strings,
    count=1
)
if "BL-CLIENT TEST 1.0.48" not in strings:
    raise SystemExit("Could not update Android test application label.")
strings_path.write_text(strings, encoding="utf-8")

icon_b64 = ROOT / "BL-CLIENT-ANDROID/assets/bl_client_test_icon.webp.b64"
if not icon_b64.is_file():
    raise SystemExit("User-provided BL-CLIENT TEST icon source is missing.")
icon_data = base64.b64decode(icon_b64.read_text(encoding="ascii").strip(), validate=True)
if len(icon_data) < 4000 or not icon_data.startswith(b"RIFF") or icon_data[8:12] != b"WEBP":
    raise SystemExit("The provided test icon is not a valid WebP asset.")
icon_dir = APP / "src/main/res/mipmap-nodpi"
icon_dir.mkdir(parents=True, exist_ok=True)
(icon_dir / "bl_client_launcher_icon.webp").write_bytes(icon_data)

manifest_path = APP / "src/main/AndroidManifest.xml"
manifest = manifest_path.read_text(encoding="utf-8")
app_start = manifest.find("<application")
app_end = manifest.find(">", app_start)
if app_start < 0 or app_end < 0:
    raise SystemExit("Android application manifest block is missing.")
app_tag = manifest[app_start:app_end + 1]
app_tag = app_tag.replace('android:icon="@mipmap/ic_launcher"', 'android:icon="@mipmap/bl_client_launcher_icon"')
app_tag = app_tag.replace('android:roundIcon="@mipmap/ic_launcher_round"', 'android:roundIcon="@mipmap/bl_client_launcher_icon"')
if 'android:icon="@mipmap/bl_client_launcher_icon"' not in app_tag:
    raise SystemExit("Could not install the new BOUNTY CLIENT TEST launcher icon.")
manifest = manifest[:app_start] + app_tag + manifest[app_end + 1:]
# Keep a visible service even after the launcher task is swiped from Recents.
service_anchor = """        <service
            android:name=".core.download.DownloadKeepAliveService"
            android:exported="false"
            android:foregroundServiceType="dataSync" />"""
service_replacement = """        <service
            android:name=".core.download.DownloadKeepAliveService"
            android:exported="false"
            android:stopWithTask="false"
            android:foregroundServiceType="dataSync" />"""
if service_anchor in manifest:
    manifest = once(manifest, service_anchor, service_replacement, "background download Recents persistence")
elif service_replacement not in manifest:
    raise SystemExit("Download service manifest declaration was not found.")
manifest_path.write_text(manifest, encoding="utf-8")

version_file.write_text("1.0.48\n", encoding="utf-8")

# 9) Strict structural checks: fail the test build rather than package a partially integrated fix.
checks = (
    (read("ui/control/BLFeaturesOverlay.kt"), (
        "prefs.cpsXPercent", "prefs.keysXPercent", "prefs.networkXPercent",
        "FeatureKeyCap(\"SPACE\"", "BLFeaturesTelemetry.pressedKeys"
    )),
    (read("ui/control/BLCpuMonitorOverlay.kt"), ('"CPU"', '"TEMP"', '"APP RAM')),
    (read("ui/control/ControlOverlay.kt"), ('drawText("BL"', "openMenu()", "toggleUi()")),
    (read("GameActivity.kt"), (
        "isKeyboardDevice(event) &&", "BLFeaturesTelemetry.clearPressedKeys()",
        "BLFeaturesTelemetry.onKeyEvent("
    )),
    (read("ui/screens/DashboardScreen.kt"), (
        "BLNavigationMenu(", "InstallSession.cancel()", "DownloadKeepAliveService.stop("
    )),
    (read("core/skin/SkinUtils.kt"), (
        "Bitmap.createBitmap(64, 32", "validateCapeFile(tempFile)", "capeRevisionState.update"
    )),
    (read("ui/dialogs/NuxDownloadProgressDialog.kt"), (
        "BackHandler(enabled = true) { onCancel() }", '"BL-CLIENT"', "remainingStageText"
    )),
)
for source, tokens in checks:
    for token in tokens:
        if token not in source:
            raise SystemExit("BOUNTY CLIENT 1.0.48 verification failed; missing: " + token)

if "android:stopWithTask=\"false\"" not in manifest:
    raise SystemExit("Download service must remain alive after Recents swipe.")
if 'applicationId = "com.bountygaming.blclient.test"' not in gradle:
    raise SystemExit("The TEST package must remain isolated from the stable app.")
if "BL-CLIENT TEST 1.0.48" not in strings:
    raise SystemExit("The TEST app label is not unique.")

print("BOUNTY CLIENT 1.0.48 TEST: independent HUD positions, external-keyboard capture, BL menu pill, CPU menu removal, shared graphics/FPS flow, shared hamburger, photo-to-cape import, explicit download cancellation, Recents persistence, TEST identity and red user icon verified.")
