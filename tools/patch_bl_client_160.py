#!/usr/bin/env python3
"""BOUNTY Launcher Android 1.1.0: universal video wallpaper, translucent UI and BL-Menu."""
from pathlib import Path
import base64
import io
import re
import shutil
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
UI = JAVA / "ui/screens"
CUSTOM = ROOT / "BL-CLIENT-ANDROID"
VERSION_FILE = ROOT / "BL_CLIENT_VERSION"
EXPECTED_BASE = "1.0.55"
TARGET_VERSION = "1.1.0"

def replace_once(path: Path, old: str, new: str, label: str) -> None:
    if not path.is_file():
        raise SystemExit(f"{label}: missing {path}")
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count == 0 and new in source:
        return
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count} in {path}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")

def replace_optional(path: Path, old: str, new: str) -> None:
    if not path.is_file():
        return
    source = path.read_text(encoding="utf-8")
    path.write_text(source.replace(old, new), encoding="utf-8")

if not VERSION_FILE.is_file() or VERSION_FILE.read_text(encoding="utf-8").strip() != EXPECTED_BASE:
    raise SystemExit(f"Expected BL_CLIENT_VERSION {EXPECTED_BASE} before applying 1.1.0 patch.")

# Use the exact user video when supplied. Until then, keep a working poster fallback.
# Never substitute an unrelated gameplay recording or claim the video is installed.
bundled_video = CUSTOM / "assets/bounty_background_loop.mp4"
assets_dir = APP / "src/main/assets"
assets_dir.mkdir(parents=True, exist_ok=True)
video_available = bundled_video.is_file()
if video_available:
    video_size = bundled_video.stat().st_size
    if not (20_000_000 <= video_size <= 100_000_000):
        raise SystemExit(f"Anime background video has an unexpected size: {video_size} bytes")
    shutil.copy2(bundled_video, assets_dir / "bounty_background_loop.mp4")
else:
    stale_copy = assets_dir / "bounty_background_loop.mp4"
    if stale_copy.exists():
        stale_copy.unlink()
    print("NOTICE: exact anime MP4 missing; use the BOUNTY poster fallback until it is supplied.")

# Install the BOUNTY poster exactly once. Older launcher revisions already carry a PNG
# with the same Android resource name; Android treats PNG/WebP variants as duplicate resources.
poster_source = CUSTOM / "assets/bl_home_background.webp"
user_primary_source = CUSTOM / "assets/user_background_primary.webp.b64"
if not user_primary_source.is_file():
    raise SystemExit("The user's primary wallpaper source is missing: BL-CLIENT-ANDROID/assets/user_background_primary.webp.b64")
try:
    user_primary_bytes = base64.b64decode(user_primary_source.read_text(encoding="ascii").strip(), validate=True)
    with Image.open(io.BytesIO(user_primary_bytes)) as user_primary_image:
        user_primary_image.load()
        if user_primary_image.format != "WEBP" or user_primary_image.width < 600 or user_primary_image.height < 300:
            raise ValueError(f"Unexpected user primary wallpaper: {user_primary_image.format} {user_primary_image.size}")
    poster_source.write_bytes(user_primary_bytes)
except Exception as exc:
    raise SystemExit(f"Cannot install the user's primary wallpaper as the Home poster: {exc}") from exc
poster_dir = APP / "src/main/res/drawable-nodpi"
poster_dir.mkdir(parents=True, exist_ok=True)
poster_webp = poster_dir / "bl_home_background.webp"
poster_png = poster_dir / "bl_home_background.png"
shutil.copy2(poster_source, poster_webp)
if poster_png.exists():
    poster_png.unlink()

# Version metadata, without changing the existing isolated TEST package id or signer.
gradle = APP / "build.gradle.kts"
text = gradle.read_text(encoding="utf-8")
text, version_count = re.subn(r"(?m)^(\s*versionCode\s*=\s*)1000055\s*$", r"\g<1>1001000", text)
if version_count == 0 and "versionCode = 1001000" not in text:
    raise SystemExit("Could not bump Android versionCode 1000055 -> 1001000.")
text = text.replace('?: "1.0.55"', '?: "1.1.0"')
if '?: "1.1.0"' not in text:
    raise SystemExit("Could not set Android versionName 1.1.0.")
if 'applicationId = "com.bountygaming.blclient"' not in text or 'applicationIdSuffix = ".featuretest"' not in text:
    raise SystemExit("The isolated BOUNTY Launcher 1.1.0 TEST package must remain side-by-side.")
if 'androidResources {' not in text:
    text = text.replace(
        "    packaging {",
        '    androidResources {\n        noCompress += "mp4"\n    }\n\n    packaging {',
        1
    )
if 'noCompress += "mp4"' not in text:
    raise SystemExit("Could not disable MP4 compression.")
gradle.write_text(text, encoding="utf-8")
VERSION_FILE.write_text(TARGET_VERSION + "\n", encoding="utf-8")

# Use the updated BOUNTY screen sources as the only player-facing launcher UI.
UI.mkdir(parents=True, exist_ok=True)
for name in ("BLHomeScene.kt", "BLLaunchExperience.kt", "BLDesignSystem.kt", "BLLauncherChrome.kt"):
    source = CUSTOM / name
    if not source.is_file():
        raise SystemExit(f"Required BOUNTY UI overlay is missing: {source}")
    shutil.copy2(source, UI / name)

# Capture BoxWithConstraints height before entering the nested LazyColumn DSL.
home_scene = UI / "BLHomeScene.kt"
replace_once(
    home_scene,
    "    BoxWithConstraints(modifier.fillMaxSize()) {",
    "    BoxWithConstraints(modifier.fillMaxSize()) {\n        val homeAvailableHeight = this.maxHeight",
    "capture Home height before nested LazyColumn scopes"
)
home_scene_text = home_scene.read_text(encoding="utf-8")
home_scene_text = home_scene_text.replace(
    "max = (maxHeight * 0.34f).coerceIn(110.dp, 174.dp)",
    "max = (homeAvailableHeight * 0.34f).coerceIn(110.dp, 174.dp)"
)
home_scene.write_text(home_scene_text, encoding="utf-8")

# Make the Android app label match the new product name.
strings = APP / "src/main/res/values/strings.xml"
replace_once(
    strings,
    '<string name="app_name">BL-Client</string>',
    '<string name="app_name">Bounty Launcher</string>',
    "app label"
)
manifest = APP / "src/main/AndroidManifest.xml"
if manifest.is_file():
    m = manifest.read_text(encoding="utf-8")
    m = m.replace('android:label="BL-Client"', 'android:label="Bounty Launcher"')
    manifest.write_text(m, encoding="utf-8")

# Fail early with repair instructions when Minecraft metadata or its runtime is missing.
game_launcher = JAVA / "core/launch/GameLauncher.kt"
replace_once(
    game_launcher,
    """        if (versionJson.exists()) {
            try {
                val detail = gson.fromJson(versionJson.readText(), VersionDetail::class.java)
                versionDetail = detail
                detail.mainClass?.let { mainClass = it }
                detail.assetIndex?.id?.let { assetIndexId = it }
                mojangJavaMajor = detail.javaVersion?.majorVersion
            } catch (e: Exception) {
                LauncherLog.w("Peluncuran", "Berkas versi ${versionJson.name} tidak terbaca: ${e.message}", e)
            }
        } else {
            LauncherLog.w("Peluncuran", "Berkas versi tidak ada: ${versionJson.absolutePath} (instance belum diunduh?)")
        }""",
    """        if (!versionJson.isFile || versionJson.length() <= 0L) {
            InstanceManager.updateInstance(context, instance.copy(isDownloaded = false))
            throw LaunchBlocked("Metadata Minecraft hilang atau kosong. Tekan «Восстановить игру» pada главной странице.")
        }
        val parsedVersion = try {
            gson.fromJson(versionJson.readText(), VersionDetail::class.java)
                ?: throw IllegalStateException("Metadata Minecraft kosong")
        } catch (e: Exception) {
            LauncherLog.e("Запуск", "Metadata versi ${versionJson.name} rusak", e)
            InstanceManager.updateInstance(context, instance.copy(isDownloaded = false))
            throw LaunchBlocked("Metadata Minecraft повреждена. Нажмите «Восстановить игру» на главной странице.")
        }
        versionDetail = parsedVersion
        parsedVersion.mainClass?.let { mainClass = it }
        parsedVersion.assetIndex?.id?.let { assetIndexId = it }
        mojangJavaMajor = parsedVersion.javaVersion?.majorVersion""",
    "validate Minecraft version metadata before launch"
)

replace_once(
    game_launcher,
    """        val runtimeHome = com.israadev.nuxlauncher.core.runtime.JavaRuntimeManager.getRuntimeHome(context, runtimeName)""",
    """        if (!com.israadev.nuxlauncher.core.runtime.JavaRuntimeManager.isRuntimeInstalled(context, runtimeName)) {
            throw LaunchBlocked("Java Runtime $runtimeName не установлен. Нажмите «Восстановить игру» или повторите подготовку Java.")
        }
        val runtimeHome = com.israadev.nuxlauncher.core.runtime.JavaRuntimeManager.getRuntimeHome(context, runtimeName)""",
    "verify selected Java Runtime before launch"
)

replace_once(
    game_launcher,
    """        val clientJar = File(versionDir, "${instance.mcVersion}.jar")
        if (clientJar.exists()) {
            classpathEntries.add(clientJar.absolutePath)
        } else {
            LauncherLog.w("Peluncuran", "Client Minecraft tidak ada: ${clientJar.absolutePath}")
        }""",
    """        val clientJar = File(versionDir, "${instance.mcVersion}.jar")
        if (!clientJar.isFile || clientJar.length() <= 0L) {
            InstanceManager.updateInstance(context, instance.copy(isDownloaded = false))
            throw LaunchBlocked("Файл Minecraft Client отсутствует или пуст. Нажмите «Восстановить игру» на главной странице.")
        }
        classpathEntries.add(clientJar.absolutePath)""",
    "block launch when Minecraft client jar is missing"
)

# Re-check existing modpack files against their declared hashes before skipping downloads.
# A stale/corrupt JAR must be removed and fetched again, otherwise a pack appears installed
# while Minecraft crashes when it tries to load the broken mod.
mod_manager = JAVA / "core/mods/NuxModManager.kt"
replace_once(
    mod_manager,
    """                        if (!targetFile.exists()) {
                            targetFile.parentFile?.mkdirs()
                            onProgress("Mengunduh mod ($currentIdx/$totalFiles): ${targetFile.name}...", currentIdx, totalFiles)
                            try {
                                downloadFile(entry.url, targetFile)
                                verifyHashes(targetFile, entry.hashes)
                                installedRelativeFiles.add(entry.relPath)
                            } catch (e: Exception) {
                                failedFiles++
                                LauncherLog.e("NuxModManager", "Gagal unduh file modpack: ${entry.url}", e)
                            }
                        } else {""",
    """                        if (targetFile.exists() && !targetFile.isFile) {
                            targetFile.deleteRecursively()
                        }
                        if (targetFile.isFile) {
                            try {
                                verifyHashes(targetFile, entry.hashes)
                            } catch (e: Exception) {
                                targetFile.delete()
                                LauncherLog.w("NuxModManager", "File modpack lama rusak, akan diunduh ulang: ${targetFile.name}", e)
                            }
                        }
                        if (!targetFile.isFile) {
                            targetFile.parentFile?.mkdirs()
                            onProgress("Mengunduh mod ($currentIdx/$totalFiles): ${targetFile.name}...", currentIdx, totalFiles)
                            try {
                                downloadFile(entry.url, targetFile)
                                verifyHashes(targetFile, entry.hashes)
                                installedRelativeFiles.add(entry.relPath)
                            } catch (e: Exception) {
                                targetFile.delete()
                                failedFiles++
                                LauncherLog.e("NuxModManager", "Gagal unduh file modpack: ${entry.url}", e)
                            }
                        } else {""",
    "verify cached Modrinth modpack artifacts before skipping downloads"
)

replace_once(
    mod_manager,
    """                        if (!targetFile.exists()) {
                            targetFile.parentFile?.mkdirs()
                            onProgress("Mengunduh mod ($currentIdx/$totalFiles): ${targetFile.name}...", currentIdx, totalFiles)
                            try {
                                downloadFile(dlUrl, targetFile)
                                verifyHashes(targetFile, info.sha1?.let { mapOf("sha1" to it) })
                                installedRelativeFiles.add(relPath)
                            } catch (e: Exception) {
                                failedFiles++
                                LauncherLog.e("NuxModManager", "Gagal unduh file modpack: $dlUrl", e)
                            }
                        } else {""",
    """                        if (targetFile.exists() && !targetFile.isFile) {
                            targetFile.deleteRecursively()
                        }
                        if (targetFile.isFile) {
                            try {
                                verifyHashes(targetFile, info.sha1?.let { mapOf("sha1" to it) })
                            } catch (e: Exception) {
                                targetFile.delete()
                                LauncherLog.w("NuxModManager", "File CurseForge lama rusak, akan diunduh ulang: ${targetFile.name}", e)
                            }
                        }
                        if (!targetFile.isFile) {
                            targetFile.parentFile?.mkdirs()
                            onProgress("Mengunduh mod ($currentIdx/$totalFiles): ${targetFile.name}...", currentIdx, totalFiles)
                            try {
                                downloadFile(dlUrl, targetFile)
                                verifyHashes(targetFile, info.sha1?.let { mapOf("sha1" to it) })
                                installedRelativeFiles.add(relPath)
                            } catch (e: Exception) {
                                targetFile.delete()
                                failedFiles++
                                LauncherLog.e("NuxModManager", "Gagal unduh file modpack: $dlUrl", e)
                            }
                        } else {""",
    "verify cached CurseForge modpack artifacts before skipping downloads"
)

mod_manager_source = mod_manager.read_text(encoding="utf-8")
if "import java.io.IOException" not in mod_manager_source:
    package_match = re.search(r"(?m)^package [^\n]+\n", mod_manager_source)
    if package_match is None:
        raise SystemExit("NuxModManager package declaration is missing.")
    mod_manager_source = (
        mod_manager_source[:package_match.end()]
        + "\nimport java.io.IOException\n"
        + mod_manager_source[package_match.end():]
    )
    mod_manager.write_text(mod_manager_source, encoding="utf-8")

# A local modpack import must report failed dependencies instead of returning success
# merely because the archive was copied. The archive remains available for retry.
replace_once(
    mod_manager,
    """                processMrpackFile(instance, destFile, context) { statusText, cur, tot ->
                    onProgress?.invoke(statusText, cur, tot)
                }""",
    """                val report = processMrpackFile(instance, destFile, context) { statusText, cur, tot ->
                    onProgress?.invoke(statusText, cur, tot)
                }
                if (report.failed > 0) {
                    return@withContext Result.failure(
                        IOException(
                            "Модпак частично установлен: ${report.installedMods} модов готово, " +
                                "${report.failed} файлов не удалось скачать. Исходный архив сохранён — повторите импорт после проверки сети."
                        )
                    )
                }""",
    "surface incomplete local modpack installation to the user"
)

# The native activity Surface must not cover the shared video background.
main_activity = JAVA / "MainActivity.kt"
main_activity_source = main_activity.read_text(encoding="utf-8")

# Add only missing imports; duplicate Kotlin imports can become conflicting references.
package_end = main_activity_source.find("\n")
if package_end < 0:
    raise SystemExit("MainActivity package declaration is missing.")
for import_line in (
    "import androidx.compose.ui.graphics.Color",
    "import androidx.compose.material3.darkColorScheme",
):
    if import_line not in main_activity_source:
        main_activity_source = (
            main_activity_source[:package_end + 1]
            + "\n"
            + import_line
            + main_activity_source[package_end + 1:]
        )
        package_end = main_activity_source.find("\n")

# Earlier 1.0.x patches may already have wrapped/reformatted MaterialTheme.
# Add the glass color scheme when there is a clear call; otherwise preserve the existing theme.
if "colorScheme = darkColorScheme(" not in main_activity_source:
    theme_match = re.search(r"MaterialTheme\s*(?:\([^{}]*\))?\s*\{", main_activity_source)
    if theme_match:
        themed_open = """MaterialTheme(
                    colorScheme = darkColorScheme(
                        primary = Color(0xB85B7897),
                        onPrimary = Color.White,
                        secondary = Color(0xAA6D8AA8),
                        onSecondary = Color.White,
                        background = Color.Transparent,
                        onBackground = Color.White,
                        surface = Color(0xB04D637D),
                        onSurface = Color.White,
                        surfaceVariant = Color(0x884D637D),
                        onSurfaceVariant = Color(0xFFE5EDF5),
                        primaryContainer = Color(0x994F6F8F),
                        onPrimaryContainer = Color.White,
                        secondaryContainer = Color(0x885B7897),
                        onSecondaryContainer = Color.White,
                        surfaceTint = Color(0xAA6D8AA8)
                    )
                ) {"""
        main_activity_source = (
            main_activity_source[:theme_match.start()]
            + themed_open
            + main_activity_source[theme_match.end():]
        )
    else:
        print("MaterialTheme call already transformed by an earlier patch; preserving its current theme.")

main_activity.write_text(main_activity_source, encoding="utf-8")

replace_once(
    main_activity,
    "color = NuxColors.Background\n                        ) {",
    "color = Color.Transparent\n                        ) {",
    "transparent root surface"
)

# Route the branded splash and first-run spotlight guide through the Activity.
# Earlier patches may have changed indentation or wrappers; match the DashboardScreen call
# structurally and keep the existing parent layout intact.
main_activity_source = main_activity.read_text(encoding="utf-8")
if "com.israadev.nuxlauncher.ui.screens.BLLaunchExperience" not in main_activity_source:
    dashboard_call = re.search(r"(?m)^(\s*)DashboardScreen\(\)\s*$", main_activity_source)
    if not dashboard_call:
        raise SystemExit("Could not locate the DashboardScreen call to connect the BOUNTY splash.")
    indent = dashboard_call.group(1)
    wrapped_call = (
        indent
        + "com.israadev.nuxlauncher.ui.screens.BLLaunchExperience {\n"
        + indent + "    DashboardScreen()\n"
        + indent + "}"
    )
    main_activity_source = (
        main_activity_source[:dashboard_call.start()]
        + wrapped_call
        + main_activity_source[dashboard_call.end():]
    )
    main_activity.write_text(main_activity_source, encoding="utf-8")
else:
    print("BOUNTY startup splash already connected to MainActivity.")

# DashboardScreen already owns one background layer behind all tabs. Feed our bundled loop
# through its existing HomeVideoLayer/MediaPlayer/TextureView path so it survives navigation.
dashboard = UI / "DashboardScreen.kt"
replace_once(
    dashboard,
    "    var hasVideoBg by remember { mutableStateOf(bgFile.exists() && bgVideoFile.exists()) }",
    """    var hasVideoBg by remember { mutableStateOf(false) }

    // Always install a real BOUNTY poster first. Attach the exact anime loop only when
    // present; missing media must never leave the launcher or Minecraft loading screen black.
    LaunchedEffect(context, bgVideoFile, bgFile) {
        val installed = withContext(Dispatchers.IO) {
            val posterReady = runCatching {
                if (!bgFile.isFile || bgFile.length() == 0L) {
                    val poster = BitmapFactory.decodeResource(context.resources, R.drawable.bl_home_background)
                        ?: error("Could not decode the BOUNTY startup poster")
                    val saved = bgFile.outputStream().use {
                        poster.compress(android.graphics.Bitmap.CompressFormat.JPEG, 90, it)
                    }
                    poster.recycle()
                    require(saved && bgFile.isFile && bgFile.length() > 0L) {
                        "Could not write the BOUNTY startup poster"
                    }
                }
                bgFile.isFile && bgFile.length() > 0L
            }.onFailure {
                android.util.Log.e("BOUNTY-LAUNCHER", "Could not install the startup poster", it)
            }.getOrDefault(false)

            val videoReady = runCatching {
                // Copy through AssetManager.open(): openFd() fails for compressed APK assets.
                // Validate the copied bytes instead of assuming the asset is stored uncompressed.
                val prefs = context.getSharedPreferences("bounty_launcher_video", Context.MODE_PRIVATE)
                val installed = prefs.getBoolean("installed_1_1_0", false) &&
                    bgVideoFile.isFile && bgVideoFile.length() in 20_000_000L..100_000_000L
                if (!installed) {
                    val temp = File(bgVideoFile.parentFile, bgVideoFile.name + ".bounty.tmp")
                    if (temp.exists()) temp.delete()
                    context.assets.open("bounty_background_loop.mp4").use { input ->
                        temp.outputStream().use { output -> input.copyTo(output) }
                    }
                    require(temp.length() in 20_000_000L..100_000_000L) {
                        "Unexpected copied background video length: ${temp.length()}"
                    }
                    if (bgVideoFile.exists() && !bgVideoFile.delete()) {
                        error("Could not replace the previous background video")
                    }
                    require(temp.renameTo(bgVideoFile)) { "Could not install the bundled background video" }
                    prefs.edit().putBoolean("installed_1_1_0", true).apply()
                }
                bgVideoFile.isFile && bgVideoFile.length() in 20_000_000L..100_000_000L
            }.onFailure {
                android.util.Log.e("BOUNTY-LAUNCHER", "Could not install the bundled video background", it)
            }.getOrDefault(false)

            posterReady to videoReady
        }
        hasCustomBg = installed.first
        hasVideoBg = installed.first && installed.second
        if (!installed.second) {
            android.util.Log.i(
                "BOUNTY-LAUNCHER",
                "Using the BOUNTY poster fallback; the exact anime loop is not bundled in this build."
            )
        }
    }""",
    "universal bundled video background installer"
)

# A failed Java extraction must stop the install immediately. Previously the result was
# ignored and the downloader marked the instance ready, leaving PLAY to fail later.
replace_once(
    dashboard,
    """            JavaRuntimeManager.extractRuntime(appContext, targetRuntime) { p, msg ->
                dl.progress = p
                dl.message = msg
            }
            // Dibatalkan lewat tombol Batal: layar sudah dikembalikan oleh pemanggil, jangan disentuh lagi.
            if (!isActive) return@start

            val res = MinecraftDownloader(appContext).downloadInstance(inst) { p, msg ->""",
    """            val runtimeResult = JavaRuntimeManager.extractRuntime(appContext, targetRuntime) { p, msg ->
                dl.progress = p
                dl.message = msg
            }
            if (!isActive) return@start
            if (runtimeResult.isFailure) {
                InstallSession.reportFailure(
                    "Gagal menyiapkan Java Runtime",
                    runtimeResult.exceptionOrNull(),
                    retryInstanceId = inst.id
                )
                return@start
            }

            val res = MinecraftDownloader(appContext).downloadInstance(inst) { p, msg ->""",
    "stop install when Java Runtime extraction fails"
)


replace_once(
    dashboard,
    """    val animateBackground = launcherSettings.homeBgAnimate &&
        !(launcherSettings.homeBgPauseOnPowerSave && powerSave)""",
    """    // The user's BOUNTY video is the permanent app background; it keeps playing while
    // launcher sections change and pauses only when Android puts the app in the background.
    val animateBackground = true""",
    "keep universal video background active"
)
replace_once(
    dashboard,
    """    val videoVolume = if (launcherSettings.homeBgSound) {
        val p = launcherSettings.homeBgVolume.coerceIn(0, 100) / 100f
        p * p
    } else {
        0f
    }""",
    """    // The bundled anime edit is always silent, even if an old saved wallpaper setting had audio enabled.
    val videoVolume = 0f""",
    "mute universal video background"
)
replace_once(
    dashboard,
    "amberScrimBrush(launcherSettings.bgDim / 100f * (if (liquid) 0.7f else 1f))",
    "amberScrimBrush((launcherSettings.bgDim / 100f * (if (liquid) 0.7f else 1f)).coerceAtMost(0.18f))",
    "keep universal video visible through non-home sections"
)
replace_once(
    dashboard,
    """        Box(
            modifier = Modifier
                .fillMaxSize()
                .background(NuxColors.Ink)
        ) {""",
    """        Box(
            modifier = Modifier.fillMaxSize()
        ) {""",
    "remove opaque dashboard background"
)

# GUI editor stays inside DashboardScreen's root Box, which already paints the
# single shared video/poster background behind every tab. Do not mount a second player here.
dashboard_source = dashboard.read_text(encoding="utf-8")
if 'if (currentTab == "gui_editor")' not in dashboard_source or "HomeBackground(" not in dashboard_source:
    raise SystemExit("GUI editor route or shared root background is missing.")

# Dialog surfaces and legacy screen backgrounds now reveal the shared video beneath them.
tokens = JAVA / "ui/theme/NuxDesignTokens.kt"
tokens_source = tokens.read_text(encoding="utf-8")
tokens_source, background_count = re.subn(
    r"(?m)^(\s*val Background\s*=\s*)Color\([^)]*\)",
    r"\1Color.Transparent",
    tokens_source,
    count=1
)
if background_count == 0 and not re.search(r"(?m)^\s*val Background\s*=\s*Color\.Transparent", tokens_source):
    raise SystemExit("NuxDesignTokens Background declaration was not found.")
tokens_source, panel_count = re.subn(
    r"(?m)^(\s*val Panel\s*=\s*)Color\([^)]*\)",
    r"\1Color(0xB04D637D)",
    tokens_source,
    count=1
)
if panel_count == 0 and not re.search(r"(?m)^\s*val Panel\s*=\s*Color\(0xB04D637D\)", tokens_source):
    raise SystemExit("NuxDesignTokens Panel declaration was not found.")
tokens_source = tokens_source.replace(
    "val Yellow: Color get() = AmberUi.AccentSoft",
    "val Yellow: Color get() = Color(0xB8C8D9EA)"
)
tokens_source = tokens_source.replace(
    "val YellowSoft: Color get() = lerp(AmberUi.AccentSoft, Color.White, 0.35f)",
    "val YellowSoft: Color get() = Color(0xB5AFC5DC)"
)
tokens.write_text(tokens_source, encoding="utf-8")

amber_theme = JAVA / "ui/theme/AmberTheme.kt"
replace_optional(amber_theme, "val Panel = Color(0xF2121110)", "val Panel = Color(0xB04D637D)")
replace_optional(amber_theme, "val Glass = Color(0xD9111111)", "val Glass = Color(0x994D6783)")

amber_ui = JAVA / "ui/theme/AmberUi.kt"
replace_optional(amber_ui, "Color(0x85000000)", "Color(0x994D6783)")
replace_optional(amber_ui, "Color(0xD11B1720)", "Color(0x994D6783)")

# Remove screen-local opaque fills that would otherwise hide the common anime video.
def edit_screen(relative: str, replacements: list[tuple[str, str]]) -> None:
    path = JAVA / relative
    if not path.is_file():
        raise SystemExit("Required BOUNTY screen source missing for glass conversion: " + relative)
    value = path.read_text(encoding="utf-8")
    for before, after in replacements:
        value = value.replace(before, after)
    path.write_text(value, encoding="utf-8")

edit_screen("ui/screens/BLInstalledVersions.kt", [
    ("private val BLVersionBg = Color(0xFF080A0D)", "private val BLVersionBg = Color.Transparent"),
    ("private val BLVersionPanel = Color(0xFF12161B)", "private val BLVersionPanel = Color(0xA64F647D)"),
    ("private val BLVersionCard = Color(0xFF171C22)", "private val BLVersionCard = Color(0x884F647D)"),
    ("private val BLVersionSelected = Color(0xFF20262E)", "private val BLVersionSelected = Color(0xAA6D8AA8)"),
    ("private val BLVersionLine = Color(0xFF303943)", "private val BLVersionLine = Color(0x66D5E4F4)"),
    ("private val BLVersionButton = Color(0xFFE9EDF1)", "private val BLVersionButton = Color(0xB85B7897)"),
    ("color = Color(0xFF101317)", "color = Color.White"),
    ("if (selected) Color(0xFF101317) else BLVersionMuted", "if (selected) Color.White else BLVersionMuted"),
    ("color = if (selected) Color(0xFF101317) else BLVersionSoft", "color = Color.White"),
    ("if (selected) Color(0xFFDDE2E8) else BLVersionLine", "if (selected) Color(0xAA6D8AA8) else BLVersionLine"),
    ("color = if (selected) Color(0xFFE7EBEF) else Color(0xFF252C34)", "color = if (selected) Color(0xAA6D8AA8) else BLVersionCard"),
    ("color = if (selected) Color(0xFF11151A) else BLVersionSoft", "color = Color.White"),
    ("Surface(color = Color(0xFF252B33), shape = RoundedCornerShape(6.dp))", "Surface(color = Color(0x884F647D), shape = RoundedCornerShape(6.dp))"),
])
edit_screen("ui/screens/BLFpsSettingsScreen.kt", [
    ("val Background = Color(0xFF050505)", "val Background = Color.Transparent"),
    ("val Card = Color(0xFF141414)", "val Card = Color(0xA64F647D)"),
    ("val Nested = Color(0xFF292929)", "val Nested = Color(0x884F647D)"),
    ("val Border = Color(0xFFBDBDBD)", "val Border = Color(0x66D5E4F4)"),
    ("val Button = Color(0xFFFFFFFF)", "val Button = Color(0xB85B7897)"),
    ("val ButtonText = Color(0xFF050505)", "val ButtonText = Color.White"),
])
edit_screen("ui/screens/BLFeaturesScreen.kt", [
    ("val Background = Color(0xFF050505)", "val Background = Color.Transparent"),
    ("val Card = Color(0xFF141414)", "val Card = Color(0xA64F647D)"),
    ("val Nested = Color(0xFF292929)", "val Nested = Color(0x884F647D)"),
    ("val Border = Color(0xFFBDBDBD)", "val Border = Color(0x66D5E4F4)"),
    ("val Button = Color(0xFFFFFFFF)", "val Button = Color(0xB85B7897)"),
    ("val ButtonText = Color(0xFF050505)", "val ButtonText = Color.White"),
    (".background(Color(0xFF080808))", ".background(Color(0x884F647D))"),
])
edit_screen("ui/screens/BLGraphicsSettingsScreen.kt", [
    (".background(Color(0xFF080A0D))", ".background(Color.Transparent)"),
    (".background(if (selected) Color.White else Color(0xFF20252D), shape)", ".background(if (selected) Color(0xB85B7897) else Color(0x884F647D), shape)"),
    (".border(1.dp, if (selected) Color.White else Color(0xFF39414B), shape)", ".border(1.dp, if (selected) Color(0x66D5E4F4) else Color(0x66D5E4F4), shape)"),
    ("color = if (selected) Color(0xFF090B0E) else Color.White,", "color = Color.White,"),
])
optional_versions_screen = JAVA / "ui/screens/BLVersionsScreen.kt"
if optional_versions_screen.is_file():
    versions_source = optional_versions_screen.read_text(encoding="utf-8")
    versions_source = versions_source.replace("        BLWinterVersionsBackground(Modifier.fillMaxSize())", "        // Shared BOUNTY anime video is the only full-screen background.")
    versions_source = versions_source.replace("0f to Color(0xA600050A)", "0f to Color(0x260A1420)")
    versions_source = versions_source.replace("0.48f to Color(0x66050B12)", "0.48f to Color(0x160A1420)")
    versions_source = versions_source.replace("1f to Color(0xB800050A)", "1f to Color(0x260A1420)")
    optional_versions_screen.write_text(versions_source, encoding="utf-8")

# The loading overlay is content above DashboardScreen's persistent video layer.
loading_ui = JAVA / "ui/components/GameLoadingOverlay.kt"
if not loading_ui.is_file():
    raise SystemExit("GameLoadingOverlay source is missing.")
loading_text = loading_ui.read_text(encoding="utf-8")
loading_text = loading_text.replace(
    "import androidx.compose.ui.Modifier",
    "import androidx.compose.ui.Modifier\nimport androidx.compose.runtime.remember\nimport androidx.compose.ui.platform.LocalContext\nimport com.israadev.nuxlauncher.core.background.HomeVideo",
    1
)
# 1.0.49 replaces this overlay with the room scene. Insert the shared video
# file reference beside the existing infinite loading animation.
if "val sharedVideoFile =" not in loading_text:
    loading_text = loading_text.replace(
        '    val transition = rememberInfiniteTransition(label = "world-loading")',
        """    val appContext = LocalContext.current.applicationContext
    val sharedVideoFile = remember(appContext) { HomeVideo.file(appContext) }
    val transition = rememberInfiniteTransition(label = "world-loading")""",
        1
    )
if "val sharedVideoFile =" not in loading_text:
    raise SystemExit("Game loading overlay could not initialize its shared video file reference.")

# The BOUNTY loading overlay places the shared loop immediately after its root Box opens.
loading_text = loading_text.replace("private val LOADING_BACKGROUND = Color(0xFF0F1115)", "private val LOADING_BACKGROUND = Color.Transparent")
loading_text = loading_text.replace(".background(LOADING_BACKGROUND)", ".background(Color.Transparent)")
loading_video_block = """        if (sharedVideoFile.isFile) {
            HomeVideoLayer(
                file = sharedVideoFile,
                volume = 0f,
                playing = true,
                ambient = null,
                onFrameReady = {},
                onFailed = {},
                modifier = Modifier.fillMaxSize()
            )
        } else {
            Image(
                painter = painterResource(R.drawable.bl_home_background),
                contentDescription = "Фон BOUNTY Launcher",
                contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxSize()
            )
        }
"""
# Older 1.0.x patches change the description text of the same static image.
# Find the resource-backed Image structurally instead of relying on its description.
poster_pattern = re.compile(
    r"(?ms)^        Image\(\s*"
    r"painter\s*=\s*painterResource\(R\.drawable\.(?:bl_loading_background|bl_room_reference)\),"
    r".*?^        \)\s*"
)
poster_match = poster_pattern.search(loading_text)
if poster_match:
    loading_text = loading_text[:poster_match.start()] + loading_video_block + loading_text[poster_match.end():]
elif "sharedVideoFile.isFile" in loading_text and "R.drawable.bl_home_background" in loading_text:
    print("Game loading overlay already uses video/poster background.")
else:
    raise SystemExit("Could not locate the Image backed by R.drawable.bl_loading_background.")

# Do not draw an opaque black plate over the persistent anime video during game startup.
draw_start = loading_text.find("            .drawBehind {")
if draw_start >= 0:
    draw_end = loading_text.find("\n    ) {", draw_start)
    if draw_end < 0:
        raise SystemExit("Could not locate game-loading decorative drawBehind block.")
    loading_text = loading_text[:draw_start] + loading_text[draw_end:]

if "sharedVideoFile.isFile" not in loading_text or "R.drawable.bl_home_background" not in loading_text:
    raise SystemExit("Game loading overlay must have both silent video playback and a non-black poster fallback.")
if "import com.israadev.nuxlauncher.core.background.HomeVideo" not in loading_text:
    raise SystemExit("Game loading overlay is missing the shared HomeVideo file provider import.")
loading_ui.write_text(loading_text, encoding="utf-8")

# Rebuild the in-game BL-Menu with the same translucent glass palette and touch feedback.
bmenu = JAVA / "BLClientBMenu.kt"
if not bmenu.is_file():
    raise SystemExit("BL-Menu source was not generated by the preceding workflow step.")
b = bmenu.read_text(encoding="utf-8")
for old, new in (
    ("private val BMenuSurface = Color(0xFF101318)", "private val BMenuSurface = Color(0xB04D637D)"),
    ("private val BMenuCard = Color(0xFF191D24)", "private val BMenuCard = Color(0x884D6783)"),
    ("private val BMenuLine = Color(0xFF303640)", "private val BMenuLine = Color(0x66D5E4F4)"),
    ("private val BMenuSelected = Color(0xFF303640)", "private val BMenuSelected = Color(0xA66D8AA8)"),
    ('"BL-CLIENT",', '"BOUNTY LAUNCHER",'),
    ('"BL-CLIENT"', '"BOUNTY LAUNCHER"'),
):
    b = b.replace(old, new)

def add_import(source: str, line: str) -> str:
    full = "import " + line
    if full in source:
        return source
    first = source.find("\n")
    if first < 0:
        raise SystemExit("Could not add B-Menu import: " + full)
    return source[:first + 1] + "\n" + full + "\n" + source[first + 1:]

for imp in (
    "androidx.compose.animation.core.animateFloatAsState",
    "androidx.compose.animation.core.tween",
    "androidx.compose.foundation.interaction.MutableInteractionSource",
    "androidx.compose.foundation.interaction.collectIsPressedAsState",
    "androidx.compose.foundation.interaction.collectIsHoveredAsState",
    "androidx.compose.foundation.hoverable",
    "androidx.compose.ui.graphics.graphicsLayer",
):
    b = add_import(b, imp)

bmenu_anchor = """    val shape = RoundedCornerShape(13.dp)
    Row(
        modifier = Modifier.fillMaxWidth().clip(shape)
            .background(if (active) BMenuSelected else BMenuCard)
            .border(1.dp, Color.White.copy(alpha = if (active) 0.18f else 0.07f), shape)
            .clickable(onClick = onClick)"""
bmenu_new = """    val shape = RoundedCornerShape(13.dp)
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val hovered by interaction.collectIsHoveredAsState()
    val scale by animateFloatAsState(
        targetValue = if (pressed) 0.96f else if (hovered) 1.012f else 1f,
        animationSpec = tween(120),
        label = "bmenu-action-press"
    )
    Row(
        modifier = Modifier.fillMaxWidth().graphicsLayer { scaleX = scale; scaleY = scale }.clip(shape)
            .background(if (active) BMenuSelected else BMenuCard)
            .border(1.dp, Color.White.copy(alpha = if (active) 0.30f else 0.14f), shape)
            .hoverable(interaction)
            .clickable(interactionSource = interaction, indication = null, onClick = onClick)"""
if bmenu_anchor in b:
    b = b.replace(bmenu_anchor, bmenu_new, 1)
elif bmenu_new not in b:
    raise SystemExit("Could not locate BL-Menu action row for press feedback.")
bmenu.write_text(b, encoding="utf-8")

# Keep the release notes and visible product name aligned with 1.1.0.
for xml in (APP / "src/main/res/values/strings_ui_misc.xml", APP / "src/main/res/values/strings_ui_home.xml"):
    if xml.is_file():
        value = xml.read_text(encoding="utf-8").replace("BL-Client", "Bounty Launcher")
        xml.write_text(value, encoding="utf-8")

print("BOUNTY Launcher 1.1.0: global silent looping video background, transparent surfaces, animated home navigation and translucent BL-Menu applied.")
