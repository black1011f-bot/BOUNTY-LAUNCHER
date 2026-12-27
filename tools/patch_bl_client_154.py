#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.50 TEST: navigation, restore, HUD sizing, Photo Mode, renderer/audio and icon fixes."""
from pathlib import Path
import base64
import os
import re
from io import BytesIO

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"

if os.environ.get("GITHUB_REF_NAME", "") != "bl-client-1.0.44-mineutils-test":
    raise SystemExit("Refusing to apply BOUNTY CLIENT 1.0.50 outside the isolated TEST branch.")

version_file = ROOT / "BL_CLIENT_VERSION"
if version_file.read_text(encoding="utf-8").strip() != "1.0.49":
    raise SystemExit("Expected BL_CLIENT_VERSION 1.0.49 before patch 1.0.50.")

def read(rel: str) -> str:
    path = JAVA / rel
    if not path.is_file():
        raise SystemExit("Required Android source missing: " + rel)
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

def add_import(source: str, name: str) -> str:
    line = "import " + name
    if line in source:
        return source
    first = source.find("\n")
    if first < 0:
        raise SystemExit("Missing Kotlin package declaration while adding " + line)
    return source[:first + 1] + "\n" + line + "\n" + source[first + 1:]

def edit(rel: str, transform) -> None:
    current = read(rel)
    updated = transform(current)
    if updated == current:
        raise SystemExit("No change made to " + rel + "; source anchor may have drifted.")
    write(rel, updated)

def matching_brace(source: str, opening: int) -> int:
    depth, state, i = 0, "code", opening
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if state == "code":
            if ch == '"':
                state = "string"
            elif ch == "'":
                state = "char"
            elif ch == "/" and nxt == "/":
                state = "line"
                i += 1
            elif ch == "/" and nxt == "*":
                state = "block"
                i += 1
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return i
        elif state == "string":
            if ch == "\\":
                i += 1
            elif ch == '"':
                state = "code"
        elif state == "char":
            if ch == "\\":
                i += 1
            elif ch == "'":
                state = "code"
        elif state == "line":
            if ch == "\n":
                state = "code"
        elif state == "block":
            if ch == "*" and nxt == "/":
                state = "code"
                i += 1
        i += 1
    raise SystemExit("Could not safely match a Kotlin code block.")

# 1) Version/package identity. This remains a separate TEST installation.
gradle_path = APP / "build.gradle.kts"
gradle = gradle_path.read_text(encoding="utf-8")
gradle, count = re.subn(r"(?m)^(\s*versionCode\s*=\s*)1000049\s*$", r"\g<1>1000050", gradle)
if count == 0 and "versionCode = 1000050" not in gradle:
    raise SystemExit("Could not bump TEST versionCode 1000049 -> 1000050.")
gradle = gradle.replace('?: "1.0.49"', '?: "1.0.50"')
if '?: "1.0.50"' not in gradle:
    raise SystemExit("Could not set TEST versionName to 1.0.50.")
if 'applicationId = "com.bountygaming.blclient.test"' not in gradle:
    raise SystemExit("TEST package ID is no longer isolated.")
gradle_path.write_text(gradle, encoding="utf-8")

strings_path = APP / "src/main/res/values/strings.xml"
strings = strings_path.read_text(encoding="utf-8")
strings, count = re.subn(
    r'(<string\s+name="app_name">).*?(</string>)',
    r'\g<1>BL-CLIENT TEST 1.0.50\g<2>',
    strings,
    count=1
)
if count != 1:
    raise SystemExit("Could not update the unique TEST application label.")
strings_path.write_text(strings, encoding="utf-8")
version_file.write_text("1.0.50\n", encoding="utf-8")

# 2) Fix the Android 8+ adaptive icon. The 1.0.49 bitmap was present in the APK,
# but brand_bl_java.py's older adaptive XML still pointed at the previous white icon.
icon_b64 = ROOT / "BL-CLIENT-ANDROID/assets/bl_client_test_icon.webp.b64"
if not icon_b64.is_file():
    raise SystemExit("The user-supplied red BOUNTY CLIENT icon source is missing.")
icon_text = "".join(icon_b64.read_text(encoding="ascii").split()).rstrip("=")
icon_text += "=" * ((-len(icon_text)) % 4)
icon_bytes = base64.b64decode(icon_text, validate=True)
if len(icon_bytes) < 4000 or not icon_bytes.startswith(b"RIFF") or icon_bytes[8:12] != b"WEBP":
    raise SystemExit("The user-supplied red icon is not a valid WebP image.")

try:
    from PIL import Image
    with Image.open(BytesIO(icon_bytes)) as opened:
        opened.load()
        if opened.width != opened.height or opened.width < 128:
            raise RuntimeError("The supplied app icon must be square and at least 128x128.")
        icon_image = opened.convert("RGBA").resize((512, 512), Image.Resampling.LANCZOS)
except Exception as exc:
    raise SystemExit("Could not decode the supplied red app icon: " + str(exc))

res = APP / "src/main/res"
drawable_nodpi = res / "drawable-nodpi"
drawable_nodpi.mkdir(parents=True, exist_ok=True)
icon_image.save(drawable_nodpi / "bl_client_test_icon.png", format="PNG", optimize=True)

foreground = res / "drawable/bl_client_test_icon_foreground.xml"
foreground.parent.mkdir(parents=True, exist_ok=True)
foreground.write_text('''<layer-list xmlns:android="http://schemas.android.com/apk/res/android">
    <item
        android:drawable="@drawable/bl_client_test_icon"
        android:gravity="center"
        android:width="72dp"
        android:height="72dp" />
</layer-list>
''', encoding="utf-8")

(res / "values/bl_client_colors.xml").write_text(
    '<resources><color name="bl_client_icon_background">#08090B</color></resources>\n',
    encoding="utf-8"
)
adaptive_dir = res / "mipmap-anydpi-v26"
adaptive_dir.mkdir(parents=True, exist_ok=True)
(adaptive_dir / "bl_client_launcher_icon.xml").write_text('''<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/bl_client_icon_background" />
    <foreground android:drawable="@drawable/bl_client_test_icon_foreground" />
    <monochrome android:drawable="@drawable/bl_client_test_icon_foreground" />
</adaptive-icon>
''', encoding="utf-8")

for density, pixels in (("mdpi", 48), ("hdpi", 72), ("xhdpi", 96), ("xxhdpi", 144), ("xxxhdpi", 192)):
    density_dir = res / ("mipmap-" + density)
    density_dir.mkdir(parents=True, exist_ok=True)
    old_xml = density_dir / "bl_client_launcher_icon.xml"
    if old_xml.exists():
        old_xml.unlink()
    icon_image.resize((pixels, pixels), Image.Resampling.LANCZOS).save(
        density_dir / "bl_client_launcher_icon.png", format="PNG", optimize=True
    )

if not (drawable_nodpi / "bl_client_test_icon.png").is_file() or not foreground.is_file():
    raise SystemExit("The red launcher icon resources were not generated.")
print("1.0.50 icon: adaptive, monochrome and density-specific launch icons now use the supplied red BOUNTY icon.")

# 3) Home layout: Account at top-left; one section menu at top-right; add Restore above Play/Mods.
home = read("ui/screens/BLHomeScene.kt")
home = once(
    home,
    "    onPlay: () -> Unit,\n",
    "    onPlay: () -> Unit,\n    onRestoreGame: () -> Unit,\n",
    "Home restore callback"
)

start = home.find("        // Главное меню и миниатюра профиля")
end = home.find("        // Две основные кнопки", start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate the home Account/menu controls.")
home_controls = r'''        // Account is anchored to the upper-left; the single section menu stays upper-right.
        Surface(
            modifier = Modifier
                .align(Alignment.TopStart)
                .padding(top = 14.dp, start = 18.dp)
                .size(43.dp)
                .clip(RoundedCornerShape(12.dp))
                .clickable(
                    interactionSource = remember { MutableInteractionSource() },
                    indication = null
                ) { onNavigate("accounts") }
                .onGloballyPositioned { guideController?.capture("profile", it.boundsInRoot()) },
            shape = RoundedCornerShape(12.dp),
            color = Color.Black.copy(alpha = 0.28f),
            border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.54f)),
            shadowElevation = 7.dp
        ) {
            Box(
                modifier = Modifier.fillMaxSize().background(Color.White.copy(alpha = 0.08f)),
                contentAlignment = Alignment.Center
            ) {
                if (profileHead != null) {
                    Image(
                        bitmap = profileHead!!,
                        contentDescription = "Голова скина профиля",
                        contentScale = ContentScale.FillBounds,
                        modifier = Modifier.fillMaxSize().padding(4.dp).clip(RoundedCornerShape(7.dp))
                    )
                } else {
                    androidx.compose.material3.Icon(
                        imageVector = Icons.Outlined.Person,
                        contentDescription = "Аккаунт",
                        tint = Color.White,
                        modifier = Modifier.size(23.dp)
                    )
                }
            }
        }

        BLNavigationMenu(
            currentTab = "home",
            modifier = Modifier.align(Alignment.TopEnd)
                .padding(top = 14.dp, end = 18.dp)
                .zIndex(12f)
                .onGloballyPositioned { guideController?.capture("menu", it.boundsInRoot()) },
            onNavigate = onNavigate,
            onOpenAbout = onOpenAbout
        )

'''
home = home[:start] + home_controls + home[end:]

bottom_start = home.find("        // Две основные кнопки стоят в нижней левой части поверх фона.")
bottom_end = home.find("        guideController?.let { BLSpotlightGuideOverlay(it) }", bottom_start)
if bottom_start < 0 or bottom_end < 0:
    raise SystemExit("Could not locate the home Play/Mods button row.")
bottom_controls = r'''        // Restore is a full-width action directly above Play and Mods.
        Column(
            modifier = Modifier.align(Alignment.BottomStart)
                .fillMaxWidth(0.54f)
                .padding(start = 20.dp, bottom = 19.dp),
            verticalArrangement = Arrangement.spacedBy(9.dp)
        ) {
            HomeGlassButton(
                label = "Восстановить игру",
                modifier = Modifier.fillMaxWidth()
                    .onGloballyPositioned { guideController?.capture("restore", it.boundsInRoot()) },
                compact = true,
                enabled = instance != null,
                onClick = onRestoreGame
            )
            Row(
                modifier = Modifier.fillMaxWidth()
                    .onGloballyPositioned { guideController?.capture("play", it.boundsInRoot()) },
                horizontalArrangement = Arrangement.spacedBy(10.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                HomeGlassButton(
                    label = "Играть",
                    modifier = Modifier.weight(0.86f),
                    primary = true,
                    enabled = instance != null && !legacyBuild,
                    onClick = onPlay
                )
                HomeGlassButton(
                    label = "Моды и текстурпаки",
                    modifier = Modifier.weight(1.35f)
                        .onGloballyPositioned { guideController?.capture("mods", it.boundsInRoot()) },
                    onClick = { onNavigate("mods") }
                )
            }
        }

'''
home = home[:bottom_start] + bottom_controls + home[bottom_end:]
write("ui/screens/BLHomeScene.kt", home)

# 4) The existing Back buttons are the navigation for inner pages. Remove the extra global
# hamburger and the duplicate hamburger layered over the GUI editor.
dashboard = read("ui/screens/DashboardScreen.kt")
nav_comment = "// Section navigation is a shared hamburger, replacing per-screen Back buttons."
if nav_comment in dashboard:
    nav_start = dashboard.rfind("\n", 0, dashboard.index(nav_comment)) + 1
    nav_if = dashboard.find('            if (currentTab != "home") {', dashboard.index(nav_comment))
    if nav_if < 0:
        raise SystemExit("The shared hamburger comment exists but its route block is missing.")
    nav_open = dashboard.find("{", nav_if)
    nav_close = matching_brace(dashboard, nav_open)
    nav_end = nav_close + 1
    if nav_end < len(dashboard) and dashboard[nav_end] == "\n":
        nav_end += 1
    dashboard = dashboard[:nav_start] + dashboard[nav_end:]
elif "Section navigation is a shared hamburger" in dashboard:
    raise SystemExit("The duplicate hamburger insertion is only partially present.")

gui_start = dashboard.find('    if (currentTab == "gui_editor") {')
if gui_start >= 0:
    gui_open = dashboard.find("{", gui_start)
    gui_close = matching_brace(dashboard, gui_open)
    after_close = gui_close + 1
    if dashboard[after_close:after_close + 8] != " else {":
        raise SystemExit("Unexpected GUI editor route boundary; refusing to remove navigation unsafely.")
    gui_end = after_close + len(" else {")
    gui_route = '''    if (currentTab == "gui_editor") {
        CustomGuiEditorScreen(
            onNavigateBack = { currentTab = "settings" },
            modifier = Modifier.fillMaxSize()
        )
    } else {'''
    dashboard = dashboard[:gui_start] + gui_route + dashboard[gui_end:]
if "BLNavigationMenu(" in dashboard:
    raise SystemExit("A launcher hamburger remains in DashboardScreen outside the Home scene.")

# 5) Real game repair: verify Mojang SHA-1 and expected size for the version JSON, client,
# libraries, asset index and every indexed asset. Delete only corrupt files, then use the
# normal verified downloader to fetch missing/damaged content.
downloader = read("core/download/MinecraftDownloader.kt")
repair_method = r'''
    suspend fun verifyAndRepairInstance(
        instance: Instance,
        onProgress: (Float, String) -> Unit
    ): Result<Unit> = withContext(Dispatchers.IO) {
        try {
            onProgress(0.02f, "Получение официального списка файлов...")
            val manifestResult = MojangManifestService.getVersionManifest()
            val manifest = manifestResult.getOrNull()
                ?: throw IOException("Не удалось получить манифест Mojang: " + manifestResult.exceptionOrNull()?.message)
            val versionItem = manifest.versions.find { it.id == instance.mcVersion }
                ?: throw IOException("Версия Minecraft " + instance.mcVersion + " отсутствует в официальном манифесте.")
            val detailResult = MojangManifestService.getVersionDetail(versionItem.url, versionItem.sha1)
            val detail = detailResult.getOrNull()
                ?: throw IOException("Не удалось получить описание файлов Minecraft: " + detailResult.exceptionOrNull()?.message)

            var checked = 0
            var repaired = 0

            fun fileIsValid(file: File, expectedSize: Long, expectedSha1: String?): Boolean {
                if (!file.isFile || file.length() <= 0L) return false
                if (expectedSize > 0L && file.length() != expectedSize) return false
                val wanted = expectedSha1?.trim()?.lowercase()
                    ?.takeIf { hash -> hash.length == 40 && hash.all { it in '0'..'9' || it in 'a'..'f' } }
                    ?: return true
                val digest = MessageDigest.getInstance("SHA-1")
                file.inputStream().buffered(1024 * 1024).use { input ->
                    val buffer = ByteArray(1024 * 1024)
                    while (true) {
                        val count = input.read(buffer)
                        if (count < 0) break
                        digest.update(buffer, 0, count)
                    }
                }
                val actual = digest.digest().joinToString("") { "%02x".format(it) }
                return actual == wanted
            }

            fun checkAndRemove(file: File?, expectedSize: Long, expectedSha1: String?) {
                checked++
                if (file == null || !file.exists()) return
                if (!fileIsValid(file, expectedSize, expectedSha1)) {
                    if (!file.delete()) {
                        throw IOException("Не удалось удалить повреждённый файл: " + file.absolutePath)
                    }
                    repaired++
                }
            }

            val versionDir = File(InstanceManager.getVersionsDir(context), instance.mcVersion)
            val versionJson = File(versionDir, SafePaths.fileName(instance.mcVersion + ".json"))
            checkAndRemove(versionJson, 0L, versionItem.sha1)

            onProgress(0.10f, "Проверка клиента Minecraft...")
            val clientJar = File(versionDir, SafePaths.fileName(instance.mcVersion + ".jar"))
            checkAndRemove(
                clientJar,
                detail.downloads?.client?.size ?: 0L,
                detail.downloads?.client?.sha1
            )

            val librariesDir = InstanceManager.getLibrariesDir(context)
            val libraries = (detail.libraries ?: emptyList()).filter { isLibraryAllowed(it) }
            val totalLibraryChecks = libraries.size.coerceAtLeast(1)
            libraries.forEachIndexed { index, library ->
                val artifact = library.downloads?.artifact
                if (artifact?.path != null) {
                    val target = SafePaths.resolveInside(librariesDir, artifact.path)
                    checkAndRemove(target, artifact.size ?: 0L, artifact.sha1)
                }
                if (index % 24 == 0) {
                    onProgress(
                        0.12f + (index.toFloat() / totalLibraryChecks) * 0.20f,
                        "Проверка библиотек (" + (index + 1) + "/" + libraries.size + ")..."
                    )
                }
            }

            val assetIndex = detail.assetIndex
            if (assetIndex != null) {
                onProgress(0.34f, "Проверка индекса игровых ресурсов...")
                val assetsDir = InstanceManager.getAssetsDir(context)
                val indexesDir = File(assetsDir, "indexes")
                if (!indexesDir.exists()) indexesDir.mkdirs()
                val indexFile = File(indexesDir, SafePaths.fileName(assetIndex.id + ".json"))
                checkAndRemove(indexFile, 0L, assetIndex.sha1)
                if (!indexFile.isFile || indexFile.length() == 0L) {
                    downloadFile(assetIndex.url, indexFile, expectedSha1 = assetIndex.sha1)
                }
                val indexContent = try {
                    gson.fromJson(indexFile.readText(Charsets.UTF_8), AssetIndexContent::class.java)
                } catch (e: Exception) {
                    indexFile.delete()
                    downloadFile(assetIndex.url, indexFile, expectedSha1 = assetIndex.sha1)
                    gson.fromJson(indexFile.readText(Charsets.UTF_8), AssetIndexContent::class.java)
                }
                val objects = indexContent.objects.entries
                val objectsDir = File(assetsDir, "objects")
                val totalObjects = objects.size.coerceAtLeast(1)
                objects.forEachIndexed { index, entry ->
                    val hash = entry.value.hash
                    if (hash.length == 40 && hash.all { it in '0'..'9' || it in 'a'..'f' }) {
                        val target = File(objectsDir, hash.substring(0, 2) + "/" + hash)
                        checkAndRemove(target, entry.value.size, hash)
                    }
                    if (index % 100 == 0) {
                        onProgress(
                            0.36f + (index.toFloat() / totalObjects) * 0.46f,
                            "Проверка ресурсов (" + (index + 1) + "/" + objects.size + ")..."
                        )
                    }
                }
            }

            // Fabric libraries are not part of Mojang's version library list; verify them separately.
            if (instance.loader.equals("fabric", ignoreCase = true) && instance.loaderVersion.isNotBlank()) {
                onProgress(0.83f, "Проверка библиотек Fabric...")
                val profileResult = com.israadev.nuxlauncher.core.fabric.FabricService.getFabricProfile(
                    instance.mcVersion, instance.loaderVersion
                )
                val profile = profileResult.getOrNull()
                    ?: throw IOException("Не удалось проверить профиль Fabric: " + profileResult.exceptionOrNull()?.message)
                profile.libraries.filter { !it.name.contains("org.lwjgl") }.forEach { library ->
                    val relativePath = com.israadev.nuxlauncher.core.fabric.FabricService.artifactToPath(library.name)
                    val target = if (relativePath != null) SafePaths.resolveInside(librariesDir, relativePath) else null
                    checkAndRemove(target, library.size ?: 0L, library.sha1)
                }
            }

            LauncherLog.event(
                "Восстановление",
                "Проверено файлов: " + checked + "; повреждено и удалено: " + repaired + "; версия " + instance.mcVersion
            )
            onProgress(
                0.45f,
                if (repaired > 0) "Найдено повреждённых файлов: " + repaired + ". Загрузка недостающих файлов..."
                else "Файлы проверены. Завершающая проверка..."
            )

            val result = downloadInstance(instance) { progress, message ->
                onProgress(0.45f + progress.coerceIn(0f, 1f) * 0.55f, message)
            }
            if (result.isSuccess) onProgress(1f, "Игра восстановлена. Все обязательные файлы проверены.")
            result
        } catch (e: Exception) {
            LauncherLog.e("Восстановление", "Проверка/восстановление " + instance.mcVersion + " завершилась ошибкой", e)
            Result.failure(e)
        }
    }

'''
anchor = "    private suspend fun downloadInstanceInternal("
if "suspend fun verifyAndRepairInstance(" not in downloader:
    pos = downloader.find(anchor)
    if pos < 0:
        raise SystemExit("Could not locate MinecraftDownloader insertion point for real file verification.")
    downloader = downloader[:pos] + repair_method + downloader[pos:]
write("core/download/MinecraftDownloader.kt", downloader)

# Add a full-screen Restore action to the real dashboard flow; it reuses InstallSession so
# pause/cancel and the existing download screen behave consistently.
dashboard = read("ui/screens/DashboardScreen.kt")
if "fun restoreInstance(inst: Instance)" not in dashboard:
    start_instance_pos = dashboard.find("    fun startInstance(inst: Instance) {")
    if start_instance_pos < 0:
        raise SystemExit("Could not locate startInstance() to add the Restore action.")
    restore_function = r'''    fun restoreInstance(inst: Instance) {
        if (InstallSession.active) return
        val appContext = context.applicationContext
        val started = InstallSession.start(
            appContext,
            inst.name,
            "Проверка игровых файлов...",
            versionLabel = "ВОССТАНОВЛЕНИЕ • Minecraft " + inst.mcVersion
        ) {
            val result = MinecraftDownloader(appContext).verifyAndRepairInstance(inst) { fraction, message ->
                InstallSession.progress.progress = fraction
                InstallSession.progress.message = message
            }
            if (!isActive) return@start
            if (result.isSuccess) {
                Toast.makeText(appContext, "Minecraft " + inst.mcVersion + " успешно восстановлен.", Toast.LENGTH_LONG).show()
            } else {
                InstallSession.reportFailure(
                    "Не удалось восстановить игру",
                    result.exceptionOrNull(),
                    retryInstanceId = inst.id
                )
            }
        }
        if (!started) Toast.makeText(context, "Другая загрузка уже выполняется.", Toast.LENGTH_SHORT).show()
    }

'''
    dashboard = dashboard[:start_instance_pos] + restore_function + dashboard[start_instance_pos:]

dashboard = once(
    dashboard,
    '                            onPlay = { selectedInstance?.let { startInstance(it) } },',
    '                            onPlay = { selectedInstance?.let { startInstance(it) } },\n                            onRestoreGame = { selectedInstance?.let { restoreInstance(it) } },',
    "wire Home Restore action"
)
# Every ordinary install should identify the selected Minecraft version in the download panel.
dashboard = dashboard.replace(
    'InstallSession.start(appContext, inst.name, runtimeMessage) {',
    'InstallSession.start(appContext, inst.name, runtimeMessage, versionLabel = "Minecraft " + inst.mcVersion) {',
    1
)
write("ui/screens/DashboardScreen.kt", dashboard)

# 6) Keep the loading window from rendering the same version twice.
loading = read("ui/components/GameLoadingOverlay.kt")
loading = once(
    loading,
    'listOf(instanceName, mcVersion, loaderLabel).filter { it.isNotBlank() }.joinToString("  •  "),',
    'listOf(mcVersion.ifBlank { instanceName }, loaderLabel).filter { it.isNotBlank() }.joinToString("  •  "),',
    "remove duplicate Minecraft version in game loading window"
)
write("ui/components/GameLoadingOverlay.kt", loading)

# 7) HUD preferences: independent size for CPS, Keystrokes and Network; separate CPU visibility.
prefs = read("core/settings/BLFeaturePrefs.kt")
prefs = once(
    prefs,
    '    val hudOpacityPercent: Int = 92,\n',
    '    val hudOpacityPercent: Int = 92,\n    val cpuMonitorEnabled: Boolean = true,\n    val cpsScalePercent: Int = 100,\n    val keysScalePercent: Int = 100,\n    val networkScalePercent: Int = 100,\n',
    "independent HUD size and CPU visibility preferences"
)
prefs = once(
    prefs,
    '        networkYPercent = networkYPercent.coerceIn(0, 90)\n',
    '        networkYPercent = networkYPercent.coerceIn(0, 90),\n        cpsScalePercent = cpsScalePercent.coerceIn(60, 180),\n        keysScalePercent = keysScalePercent.coerceIn(60, 180),\n        networkScalePercent = networkScalePercent.coerceIn(60, 180)\n',
    "sanitize individual HUD sizes"
)
prefs = once(
    prefs,
    '            keystrokesHudEnabled = p.getBoolean("keystrokes_enabled", false),\n',
    '            keystrokesHudEnabled = p.getBoolean("keystrokes_enabled", false),\n            cpuMonitorEnabled = p.getBoolean("cpu_monitor_enabled", true),\n            cpsScalePercent = p.getInt("cps_scale", p.getInt("hud_scale", 100)),\n            keysScalePercent = p.getInt("keys_scale", p.getInt("hud_scale", 100)),\n            networkScalePercent = p.getInt("network_scale", p.getInt("hud_scale", 100)),\n',
    "load CPU and individual HUD sizes"
)
prefs = once(
    prefs,
    '            .putBoolean("keystrokes_enabled", next.keystrokesHudEnabled)\n',
    '            .putBoolean("keystrokes_enabled", next.keystrokesHudEnabled)\n            .putBoolean("cpu_monitor_enabled", next.cpuMonitorEnabled)\n            .putInt("cps_scale", next.cpsScalePercent)\n            .putInt("keys_scale", next.keysScalePercent)\n            .putInt("network_scale", next.networkScalePercent)\n',
    "persist CPU and individual HUD sizes"
)
write("core/settings/BLFeaturePrefs.kt", prefs)

featuresOverlay = read("ui/control/BLFeaturesOverlay.kt")
featuresOverlay = once(
    featuresOverlay,
    '            val scale = prefs.hudScalePercent.coerceIn(60, 160) / 100f\n',
    '            val cpsScale = prefs.cpsScalePercent.coerceIn(60, 180) / 100f\n            val keysScale = prefs.keysScalePercent.coerceIn(60, 180) / 100f\n            val networkScale = prefs.networkScalePercent.coerceIn(60, 180) / 100f\n',
    "independent runtime HUD scale values"
)
scale_line = '.graphicsLayer { this.alpha = alpha; scaleX = scale; scaleY = scale }'
featuresOverlay = once(
    featuresOverlay, scale_line,
    '.graphicsLayer { this.alpha = alpha; scaleX = cpsScale; scaleY = cpsScale }',
    "CPS independent scale"
)
featuresOverlay = once(
    featuresOverlay, scale_line,
    '.graphicsLayer { this.alpha = alpha; scaleX = keysScale; scaleY = keysScale }',
    "Keystrokes independent scale"
)
featuresOverlay = once(
    featuresOverlay, scale_line,
    '.graphicsLayer { this.alpha = alpha; scaleX = networkScale; scaleY = networkScale }',
    "Network independent scale"
)
write("ui/control/BLFeaturesOverlay.kt", featuresOverlay)

featuresScreen = read("ui/screens/BLFeaturesScreen.kt")
featuresScreen = featuresScreen.replace(
    "Режим скриншотов: скрывает информационные индикаторы BL-Features. HUD Minecraft и экранные кнопки пока не меняет.",
    "Скрывает HUD Minecraft, CPU и игровые индикаторы BOUNTY. Кнопка меню клиента остаётся доступной."
)
cpu_card = '''            FeatureToggleCard(
                title = "CPU Monitor",
                description = "Монитор процессора, температуры и памяти. Его положение и размер настраиваются в редакторе раскладки.",
                icon = Icons.Outlined.Memory,
                checked = config.cpuMonitorEnabled,
                onCheckedChange = { enabled -> BLFeaturePrefs.update(context) { it.copy(cpuMonitorEnabled = enabled) } }
            )
'''
if "title = \"CPU Monitor\"" not in featuresScreen:
    featuresScreen = once(
        featuresScreen,
        '            FeatureSectionHeader("HUD & CONTROLS", "Настройка положения и внешнего вида игровых индикаторов.")',
        cpu_card + '            FeatureSectionHeader("HUD & CONTROLS", "Настройка положения и размера каждого игрового индикатора.")',
        "CPU Monitor toggle in HUD settings"
    )
featuresScreen = once(
    featuresScreen,
    '    var scale by remember(config.hudScalePercent) { mutableIntStateOf(config.hudScalePercent) }\n',
    '    var cpsScale by remember(config.cpsScalePercent) { mutableIntStateOf(config.cpsScalePercent) }\n    var keysScale by remember(config.keysScalePercent) { mutableIntStateOf(config.keysScalePercent) }\n    var networkScale by remember(config.networkScalePercent) { mutableIntStateOf(config.networkScalePercent) }\n',
    "individual HUD scale editor state"
)
featuresScreen = once(
    featuresScreen,
    '            val previewScale = scale / 100f\n',
    '            val cpsPreviewScale = cpsScale / 100f\n            val keysPreviewScale = keysScale / 100f\n            val networkPreviewScale = networkScale / 100f\n',
    "individual HUD preview scale state"
)
preview_scale_line = '.graphicsLayer { scaleX = previewScale; scaleY = previewScale; alpha = previewAlpha }'
featuresScreen = once(
    featuresScreen, preview_scale_line,
    '.graphicsLayer { scaleX = cpsPreviewScale; scaleY = cpsPreviewScale; alpha = previewAlpha }',
    "CPS preview scale"
)
featuresScreen = once(
    featuresScreen, preview_scale_line,
    '.graphicsLayer { scaleX = keysPreviewScale; scaleY = keysPreviewScale; alpha = previewAlpha }',
    "Keystrokes preview scale"
)
featuresScreen = once(
    featuresScreen, preview_scale_line,
    '.graphicsLayer { scaleX = networkPreviewScale; scaleY = networkPreviewScale; alpha = previewAlpha }',
    "Network preview scale"
)
featuresScreen = once(
    featuresScreen,
    '        HudSlider("По вертикали", cpsY, 0..90) { cpsY = it }\n',
    '        HudSlider("По вертикали", cpsY, 0..90) { cpsY = it }\n        HudSlider("Размер", cpsScale, 60..180) { cpsScale = it }\n',
    "CPS size control"
)
featuresScreen = once(
    featuresScreen,
    '        HudSlider("По вертикали", keysY, 0..90) { keysY = it }\n',
    '        HudSlider("По вертикали", keysY, 0..90) { keysY = it }\n        HudSlider("Размер", keysScale, 60..180) { keysScale = it }\n',
    "Keystrokes size control"
)
featuresScreen = once(
    featuresScreen,
    '        HudSlider("По вертикали", networkY, 0..90) { networkY = it }\n',
    '        HudSlider("По вертикали", networkY, 0..90) { networkY = it }\n        HudSlider("Размер", networkScale, 60..180) { networkScale = it }\n',
    "Network size control"
)
featuresScreen = once(
    featuresScreen,
    '        HudSlider("Размер всех элементов", scale, 60..160) { scale = it }\n',
    '',
    "remove shared HUD size slider"
)
featuresScreen = once(
    featuresScreen,
    '                        networkXPercent = networkX, networkYPercent = networkY,\n                        hudScalePercent = scale, hudOpacityPercent = opacity\n',
    '                        networkXPercent = networkX, networkYPercent = networkY,\n                        cpsScalePercent = cpsScale, keysScalePercent = keysScale,\n                        networkScalePercent = networkScale, hudOpacityPercent = opacity\n',
    "save independent HUD sizes"
)
featuresScreen = featuresScreen.replace(
    "Сетевой индикатор и телеметрия соединения. Ping появится при подключении игрового источника данных.",
    "Показывает измеренную сетевую задержку до игрового сервера после подключения."
)
write("ui/screens/BLFeaturesScreen.kt", featuresScreen)

# 8) CPU panel now follows the FPS layout element's real size; its independent toggle hides it.
cpuOverlay = read("ui/control/BLCpuMonitorOverlay.kt")
cpuOverlay = add_import(cpuOverlay, "com.israadev.nuxlauncher.core.settings.BLFeaturePrefs")
cpuOverlay = once(
    cpuOverlay,
    '    fps: Int,\n    modifier: Modifier = Modifier,',
    '    fps: Int,\n    widthDp: Int = 226,\n    heightDp: Int = 58,\n    modifier: Modifier = Modifier,',
    "CPU layout dimensions"
)
cpuOverlay = once(
    cpuOverlay,
    '    val context = LocalContext.current\n',
    '    val context = LocalContext.current\n    val featurePrefs by BLFeaturePrefs.settings.collectAsState()\n    if (!featurePrefs.cpuMonitorEnabled || featurePrefs.photoModeEnabled) return\n',
    "CPU visibility and Photo Mode"
)
cpuOverlay = once(
    cpuOverlay,
    '        modifier = modifier.width(226.dp),',
    '        modifier = modifier.width(widthDp.coerceIn(180, 360).dp)\n            .height(heightDp.coerceIn(58, 180).dp),',
    "CPU panel responsive width and height"
)
cpuOverlay = add_import(cpuOverlay, "androidx.compose.foundation.rememberScrollState")
cpuOverlay = add_import(cpuOverlay, "androidx.compose.foundation.verticalScroll")
cpuOverlay = once(
    cpuOverlay,
    '            modifier = Modifier.padding(horizontal = 10.dp, vertical = 8.dp),',
    '            modifier = Modifier.padding(horizontal = 10.dp, vertical = 8.dp)\n                .verticalScroll(rememberScrollState()),',
    "scrollable resizable CPU metrics content"
)
write("ui/control/BLCpuMonitorOverlay.kt", cpuOverlay)

controlOverlay = read("ui/control/ControlOverlay.kt")
controlOverlay = once(
    controlOverlay,
    'widthDp = maxOf(source.widthDp, FPS_HUD_MIN_WIDTH_DP),\n                        heightDp = maxOf(source.heightDp, FPS_HUD_MIN_HEIGHT_DP)',
    'widthDp = source.widthDp.coerceIn(180, 360),\n                        heightDp = source.heightDp.coerceIn(58, 180)',
    "remove forced CPU panel dimensions"
)
controlOverlay = once(
    controlOverlay,
    'if (show && fpsHudEnabled && !featurePrefs.photoModeEnabled) {',
    'if (show && featurePrefs.cpuMonitorEnabled && !featurePrefs.photoModeEnabled) {',
    "CPU panel independent of generic FPS toggle"
)
controlOverlay = once(
    controlOverlay,
    '"KEYBOARD" -> if (controlsVisible) {',
    '"KEYBOARD" -> if (controlsVisible && !featurePrefs.photoModeEnabled) {',
    "hide keyboard overlay in Photo Mode"
)
controlOverlay = once(
    controlOverlay,
    '"HIDE_GUI" -> if (!hasPill) {',
    '"HIDE_GUI" -> if (!hasPill && !featurePrefs.photoModeEnabled) {',
    "hide standalone GUI toggle in Photo Mode"
)
controlOverlay = once(
    controlOverlay,
    '} else if (controlsVisible && ControlShowMode.visible(btn.showMode, inMenu)) {',
    '} else if (!featurePrefs.photoModeEnabled && controlsVisible && ControlShowMode.visible(btn.showMode, inMenu)) {',
    "hide ordinary touch controls in Photo Mode while keeping the menu pill"
)
cpu_call = re.compile(
    r'BLCpuMonitorOverlay\(\s*fps = fps\(\),\s*modifier = place,\s*onOpenMenu = onOpenMenu\s*\)',
    re.MULTILINE
)
controlOverlay, cpu_call_count = cpu_call.subn(
    '''BLCpuMonitorOverlay(
                                    fps = fps(),
                                    widthDp = btn.widthDp,
                                    heightDp = btn.heightDp,
                                    modifier = place,
                                    onOpenMenu = onOpenMenu
                                )''',
    controlOverlay,
    count=1
)
if cpu_call_count != 1:
    if "widthDp = btn.widthDp" not in controlOverlay:
        raise SystemExit("Could not connect the CPU monitor to the editable layout dimensions.")
write("ui/control/ControlOverlay.kt", controlOverlay)

# The layout editor can resize the CPU system widget; old 84x26 defaults are migrated once
# to a usable 226x58 starting size. After migration, the player may reduce or increase it.
buttonDialog = read("ui/screens/ControlButtonDialog.kt")
width_label = next(
    (
        line for line in buttonDialog.splitlines()
        if 'label = "' in line and any(label in line for label in ("Lebar tombol:", "Ширина кнопки:", "Button width:"))
    ),
    None
)
if width_label is None:
    if 'label = if (button.isSystem && button.systemAction == "FPS") "Ширина CPU-монитора:"' not in buttonDialog:
        raise SystemExit("Could not locate CPU width label anchor in ControlButtonDialog.")
else:
    indent = width_label[:len(width_label) - len(width_label.lstrip())]
    buttonDialog = buttonDialog.replace(
        width_label,
        indent + 'label = if (button.isSystem && button.systemAction == "FPS") "Ширина CPU-монитора:" else "Ширина кнопки:",',
        1
    )
buttonDialog = once(
    buttonDialog,
    'range = ControlLimits.MIN_SIZE_DP.toFloat()..ControlLimits.MAX_WIDTH_DP.toFloat(),',
    'range = (if (button.isSystem && button.systemAction == "FPS") 180f else ControlLimits.MIN_SIZE_DP.toFloat())..ControlLimits.MAX_WIDTH_DP.toFloat(),',
    "CPU minimum width slider"
)
buttonDialog = once(
    buttonDialog,
    'label = if (button.isMenuPill()) "Ukuran tombol menu:" else "Tinggi tombol:",',
    'label = if (button.isMenuPill()) "Ukuran tombol menu:" else if (button.isSystem && button.systemAction == "FPS") "Высота CPU-монитора:" else "Tinggi tombol:",',
    "CPU height slider label"
)
buttonDialog = once(
    buttonDialog,
    'range = ControlLimits.MIN_SIZE_DP.toFloat()..ControlLimits.MAX_HEIGHT_DP.toFloat(),',
    'range = (if (button.isSystem && button.systemAction == "FPS") 58f else ControlLimits.MIN_SIZE_DP.toFloat())..ControlLimits.MAX_HEIGHT_DP.toFloat(),',
    "CPU minimum height slider"
)
buttonDialog = buttonDialog.replace(
    'Note("🔒 Tombol bawaan launcher: fungsinya tetap dan tidak bisa dihapus.")',
    'Note("Fungsi tombol tetap. CPU Monitor dapat dipindah dan diubah ukurannya di sini; visibilitasnya diatur pada BL-Features.")'
)
write("ui/screens/ControlButtonDialog.kt", buttonDialog)

layoutManager = read("core/controls/ControlLayoutManager.kt")
old_loaded = '''                    } else {
                        _buttons.value = loaded
                    }
'''
new_loaded = '''                    } else {
                        val normalized = loaded.map { button ->
                            if (button.isSystem && button.systemAction == "FPS") {
                                button.copy(
                                    widthDp = if (button.widthDp < 180) 226 else button.widthDp.coerceAtMost(360),
                                    heightDp = if (button.heightDp < 58) 58 else button.heightDp.coerceAtMost(180)
                                )
                            } else button
                        }
                        _buttons.value = normalized
                        if (normalized != loaded) save(context, normalized)
                    }
'''
layoutManager = once(layoutManager, old_loaded, new_loaded, "migrate saved CPU monitor layout size")
# New default layouts also start with a full-width CPU monitor rather than the old tiny FPS label.
layoutManager = layoutManager.replace(
    'id = "sys_fps", name = "FPS",\n                xPercent = 11f, yPercent = 9f, widthDp = 84, heightDp = 26,',
    'id = "sys_fps", name = "FPS",\n                xPercent = 11f, yPercent = 9f, widthDp = 226, heightDp = 58,'
)
write("core/controls/ControlLayoutManager.kt", layoutManager)

# 9) Photo Mode toggles Minecraft's real F1 HUD key and keeps only the BL menu pill accessible.
game = read("GameActivity.kt")
game = add_import(game, "com.israadev.nuxlauncher.core.settings.BLFeaturePrefs")
game = once(
    game,
    '    val launcherSettings by SettingsManager.settings.collectAsState()\n',
    '''    val launcherSettings by SettingsManager.settings.collectAsState()
    val featureSettings by BLFeaturePrefs.settings.collectAsState()
    LaunchedEffect(Unit) { BLFeaturePrefs.load(context) }
    var photoModeApplied by remember { mutableStateOf(false) }
    LaunchedEffect(isGameRendering, featureSettings.photoModeEnabled) {
        if (isGameRendering && photoModeApplied != featureSettings.photoModeEnabled) {
            CallbackBridge.sendKeyPress(LwjglGlfwKeycode.GLFW_KEY_F1, true)
            CallbackBridge.sendKeyPress(LwjglGlfwKeycode.GLFW_KEY_F1, false)
            photoModeApplied = featureSettings.photoModeEnabled
        }
    }
''',
    "Minecraft F1 HUD integration for Photo Mode"
)
game = once(
    game,
    'Os.setenv("ALSOFT_DRIVERS", "opensl", true)',
    'Os.setenv("ALSOFT_DRIVERS", "aaudio,opensl", true)\n                Os.setenv("ALSOFT_LOGLEVEL", "2", true)',
    "OpenAL AAudio with OpenSL fallback"
)
write("GameActivity.kt", game)

# 10) Use MobileGlues on the Galaxy A16 for supported Minecraft releases when Auto is selected.
# This avoids the known Mali/Krypton incompatibility path without overriding a player's manual choice.
renderer = read("core/renderer/NuxRendererRegistry.kt")
renderer = add_import(renderer, "android.os.Build")
renderer = once(
    renderer,
    '        if (selectedId.equals("auto", ignoreCase = true)) {\n            val isModernMc = isModernMinecraft(mcVersion)\n',
    '''        if (selectedId.equals("auto", ignoreCase = true)) {
            val isModernMc = isModernMinecraft(mcVersion)
            val model = Build.MODEL.orEmpty()
            val device = Build.DEVICE.orEmpty()
            val isGalaxyA16 = model.startsWith("SM-A165", ignoreCase = true) ||
                model.startsWith("SM-A166", ignoreCase = true) ||
                device.contains("a16", ignoreCase = true)
            val versionParts = mcVersion.split(".")
            val minor = versionParts.getOrNull(1)?.toIntOrNull() ?: 0
            val patch = versionParts.getOrNull(2)?.takeWhile { it.isDigit() }?.toIntOrNull() ?: 0
            val mobileGluesSupported = minor in 17..20 || (minor == 21 && patch <= 1)
            if (isGalaxyA16 && mobileGluesSupported && hasMobileGlues) {
                return RENDERER_MOBILEGLUES
            }
''',
    "Galaxy A16 automatic renderer compatibility"
)
write("core/renderer/NuxRendererRegistry.kt", renderer)

# 11) Improve download metrics. If the downloader's instantaneous byte-rate sample is zero,
# derive a rolling rate from the actual byte counter so ETA/speed still appear during parallel downloads.
downloadDialog = read("ui/dialogs/NuxDownloadProgressDialog.kt")
downloadDialog = add_import(downloadDialog, "android.os.SystemClock")
downloadDialog = add_import(downloadDialog, "androidx.compose.runtime.mutableLongStateOf")
downloadDialog = once(
    downloadDialog,
    '    val fraction = progress.coerceIn(0f, 1f)\n',
    '''    val fraction = progress.coerceIn(0f, 1f)
    var sampleBaseBytes by remember(bytesTotal) { mutableLongStateOf(bytesRead) }
    var sampleBaseTime by remember(bytesTotal) { mutableLongStateOf(SystemClock.elapsedRealtime()) }
    var sampledSpeed by remember(bytesTotal) { mutableLongStateOf(0L) }
    LaunchedEffect(bytesRead, bytesTotal, isPaused) {
        val now = SystemClock.elapsedRealtime()
        if (isPaused) {
            sampleBaseBytes = bytesRead
            sampleBaseTime = now
            sampledSpeed = 0L
        } else {
            val elapsed = now - sampleBaseTime
            if (elapsed >= 350L) {
                val delta = (bytesRead - sampleBaseBytes).coerceAtLeast(0L)
                sampledSpeed = if (delta > 0L) delta * 1000L / elapsed else 0L
                sampleBaseBytes = bytesRead
                sampleBaseTime = now
            }
        }
    }
    val effectiveSpeed = if (bytesPerSecond > 0L) bytesPerSecond else sampledSpeed
''',
    "rolling download speed sample"
)
downloadDialog = once(
    downloadDialog,
    'val speedText = if (bytesPerSecond > 0L) {\n        String.format(Locale.US, "%.1f MB/s", bytesPerSecond / (1024f * 1024f))',
    'val speedText = if (effectiveSpeed > 0L) {\n        String.format(Locale.US, "%.1f MB/s", effectiveSpeed / (1024f * 1024f))',
    "display real measured download speed"
)
downloadDialog = once(
    downloadDialog,
    'val etaText = if (hasByteTotal && bytesPerSecond > 0L && bytesTotal > bytesRead) {\n        val seconds = ceil((bytesTotal - bytesRead).toDouble() / bytesPerSecond.toDouble()).toLong()',
    'val etaText = if (hasByteTotal && effectiveSpeed > 0L && bytesTotal > bytesRead) {\n        val seconds = ceil((bytesTotal - bytesRead).toDouble() / effectiveSpeed.toDouble()).toLong()',
    "display remaining download time from rolling speed"
)
write("ui/dialogs/NuxDownloadProgressDialog.kt", downloadDialog)

# 12) First-run tutorial: current controls, the new Restore action and compact landscape-safe layout.
guide = read("ui/screens/BLSpotlightGuide.kt")
guide = add_import(guide, "androidx.compose.foundation.rememberScrollState")
guide = add_import(guide, "androidx.compose.foundation.verticalScroll")
guide = guide.replace(
    "Одна кнопка с тремя полосками открывает все разделы клиента. На главной нет пункта «Главная», а внутри разделов он появляется для быстрого возврата.",
    "Меню с тремя полосками находится справа сверху и открывает разделы клиента. Кнопка «Аккаунт» теперь слева сверху."
)
guide = guide.replace(
    "Здесь указан твой игровой профиль. Нажми «АККАУНТЫ», чтобы добавить новый профиль или сменить текущий.",
    "Кнопка слева сверху открывает аккаунты: здесь можно добавить профиль или сменить текущий."
)
restore_step = '''        BLGuideStep(
            "restore",
            "ВОССТАНОВИТЬ ИГРУ",
            "Кнопка проверяет игровые файлы по официальным контрольным суммам, удаляет повреждённые и скачивает недостающие."
        ),
'''
if '"restore",' not in guide:
    guide = once(
        guide,
        '        BLGuideStep(\n            "play",',
        restore_step + '        BLGuideStep(\n            "play",',
        "add Restore tutorial step"
    )
guide = guide.replace(
    "При первой установке кнопка скачает нужные файлы. Когда игра готова, эта же кнопка запускает Minecraft.",
    "Кнопка запускает выбранную версию Minecraft. Если файлы повреждены или отсутствуют, используй «Восстановить игру»."
)
guide = once(
    guide,
    '.padding(horizontal = 16.dp, vertical = 13.dp),\n            verticalArrangement = Arrangement.spacedBy(9.dp)',
    '.padding(horizontal = 16.dp, vertical = 13.dp)\n                .heightIn(max = (maxHeight - 20.dp).coerceAtLeast(140.dp))\n                .verticalScroll(rememberScrollState()),\n            verticalArrangement = Arrangement.spacedBy(7.dp)',
    "landscape-safe scrollable tutorial panel"
)
write("ui/screens/BLSpotlightGuide.kt", guide)

# 13) Most NuxButton call sites inherited the white accent as their default fill. Default them
# to dark glass; explicit primary/selected buttons keep their authored accent colors and actions.
components = read("ui/components/NuxComponents.kt")
components = once(
    components,
    '    backgroundColor: Color = NuxColors.ForestGreen,',
    '    backgroundColor: Color = NuxColors.SurfaceElevated,',
    "dark-glass default for secondary buttons"
)
write("ui/components/NuxComponents.kt", components)

# 14) Structural verification: stop the build if a requested integration was only partially patched.
checks = {
    "ui/screens/BLHomeScene.kt": (
        'Alignment.TopStart', 'Alignment.TopEnd', 'onRestoreGame', 'capture("restore"',
        'label = "Восстановить игру"'
    ),
    "ui/screens/DashboardScreen.kt": (
        "fun restoreInstance(inst: Instance)", "verifyAndRepairInstance(inst)",
        "onRestoreGame = { selectedInstance?.let { restoreInstance(it) } }",
        "onNavigateBack = { currentTab = \"settings\" }"
    ),
    "core/download/MinecraftDownloader.kt": (
        "suspend fun verifyAndRepairInstance(", "MessageDigest.getInstance(\"SHA-1\")",
        "assetIndex.sha1", "detail.downloads?.client?.sha1"
    ),
    "core/settings/BLFeaturePrefs.kt": (
        "cpuMonitorEnabled", "cpsScalePercent", "keysScalePercent", "networkScalePercent"
    ),
    "ui/control/BLFeaturesOverlay.kt": ("cpsScale", "keysScale", "networkScale"),
    "ui/screens/BLFeaturesScreen.kt": ("CPU Monitor", "cpsScale", "keysScale", "networkScale"),
    "ui/control/BLCpuMonitorOverlay.kt": ("widthDp: Int = 226", "featurePrefs.cpuMonitorEnabled"),
    "ui/control/ControlOverlay.kt": (
        "widthDp = btn.widthDp", "featurePrefs.cpuMonitorEnabled",
        "!featurePrefs.photoModeEnabled && controlsVisible"
    ),
    "ui/screens/ControlButtonDialog.kt": ("Ширина CPU-монитора:", "Высота CPU-монитора:"),
    "GameActivity.kt": ("GLFW_KEY_F1", "aaudio,opensl"),
    "core/renderer/NuxRendererRegistry.kt": ("isGalaxyA16", "mobileGluesSupported"),
    "ui/dialogs/NuxDownloadProgressDialog.kt": ("effectiveSpeed", "sampledSpeed"),
    "ui/screens/BLSpotlightGuide.kt": ('"restore",', "verticalScroll(rememberScrollState())"),
    "ui/components/NuxComponents.kt": ("backgroundColor: Color = NuxColors.SurfaceElevated",)
}
for rel, tokens in checks.items():
    text = read(rel)
    for token in tokens:
        if token not in text:
            raise SystemExit("1.0.50 source verification failed in " + rel + ": missing " + token)

if "BLNavigationMenu(" in dashboard:
    raise SystemExit("A duplicate global section menu is still present in DashboardScreen.")
if "versionCode = 1000050" not in gradle or "BL-CLIENT TEST 1.0.50" not in strings:
    raise SystemExit("1.0.50 TEST package identity is inconsistent.")
if 'applicationId = "com.bountygaming.blclient.test"' not in gradle:
    raise SystemExit("1.0.50 must remain a side-by-side TEST application.")
if not (adaptive_dir / "bl_client_launcher_icon.xml").read_text(encoding="utf-8").count("@drawable/bl_client_test_icon_foreground"):
    raise SystemExit("Android 8+ adaptive icon still does not point at the supplied red icon.")
if "FpsText(btn, place" in controlOverlay:
    raise SystemExit("The CPU system control is still rendering the old, non-resizable FPS text widget.")

print("BOUNTY CLIENT 1.0.50 TEST: single Home menu, Account left, Restore with SHA-1 repair, unique game version label, adjustable CPU/CPS/Keystrokes/Network HUD, functional Photo Mode F1 HUD toggle, A16 MobileGlues Auto selection, AAudio/OpenSL audio, live ETA/speed, red adaptive icon, dark secondary buttons and updated tutorial.")
)
if width_label.search(buttonDialog):
    buttonDialog = width_label.sub(
        r'\\1label = if (button.isSystem && button.systemAction == "FPS") "Ширина CPU-монитора:" else "Ширина кнопки:",',
        buttonDialog,
        count=1
    )
elif 'label = if (button.isSystem && button.systemAction == "FPS") "Ширина CPU-монитора:"' not in buttonDialog:
    raise SystemExit("Could not locate CPU width label anchor in ControlButtonDialog.")
buttonDialog = once(
    buttonDialog,
    'range = ControlLimits.MIN_SIZE_DP.toFloat()..ControlLimits.MAX_WIDTH_DP.toFloat(),',
    'range = (if (button.isSystem && button.systemAction == "FPS") 180f else ControlLimits.MIN_SIZE_DP.toFloat())..ControlLimits.MAX_WIDTH_DP.toFloat(),',
    "CPU minimum width slider"
)
buttonDialog = once(
    buttonDialog,
    'label = if (button.isMenuPill()) "Ukuran tombol menu:" else "Tinggi tombol:",',
    'label = if (button.isMenuPill()) "Ukuran tombol menu:" else if (button.isSystem && button.systemAction == "FPS") "Высота CPU-монитора:" else "Tinggi tombol:",',
    "CPU height slider label"
)
buttonDialog = once(
    buttonDialog,
    'range = ControlLimits.MIN_SIZE_DP.toFloat()..ControlLimits.MAX_HEIGHT_DP.toFloat(),',
    'range = (if (button.isSystem && button.systemAction == "FPS") 58f else ControlLimits.MIN_SIZE_DP.toFloat())..ControlLimits.MAX_HEIGHT_DP.toFloat(),',
    "CPU minimum height slider"
)
buttonDialog = buttonDialog.replace(
    'Note("🔒 Tombol bawaan launcher: fungsinya tetap dan tidak bisa dihapus.")',
    'Note("Fungsi tombol tetap. CPU Monitor dapat dipindah dan diubah ukurannya di sini; visibilitasnya diatur pada BL-Features.")'
)
write("ui/screens/ControlButtonDialog.kt", buttonDialog)

layoutManager = read("core/controls/ControlLayoutManager.kt")
old_loaded = '''                    } else {
                        _buttons.value = loaded
                    }
'''
new_loaded = '''                    } else {
                        val normalized = loaded.map { button ->
                            if (button.isSystem && button.systemAction == "FPS") {
                                button.copy(
                                    widthDp = if (button.widthDp < 180) 226 else button.widthDp.coerceAtMost(360),
                                    heightDp = if (button.heightDp < 58) 58 else button.heightDp.coerceAtMost(180)
                                )
                            } else button
                        }
                        _buttons.value = normalized
                        if (normalized != loaded) save(context, normalized)
                    }
'''
layoutManager = once(layoutManager, old_loaded, new_loaded, "migrate saved CPU monitor layout size")
# New default layouts also start with a full-width CPU monitor rather than the old tiny FPS label.
layoutManager = layoutManager.replace(
    'id = "sys_fps", name = "FPS",\n                xPercent = 11f, yPercent = 9f, widthDp = 84, heightDp = 26,',
    'id = "sys_fps", name = "FPS",\n                xPercent = 11f, yPercent = 9f, widthDp = 226, heightDp = 58,'
)
write("core/controls/ControlLayoutManager.kt", layoutManager)

# 9) Photo Mode toggles Minecraft's real F1 HUD key and keeps only the BL menu pill accessible.
game = read("GameActivity.kt")
game = add_import(game, "com.israadev.nuxlauncher.core.settings.BLFeaturePrefs")
game = once(
    game,
    '    val launcherSettings by SettingsManager.settings.collectAsState()\n',
    '''    val launcherSettings by SettingsManager.settings.collectAsState()
    val featureSettings by BLFeaturePrefs.settings.collectAsState()
    LaunchedEffect(Unit) { BLFeaturePrefs.load(context) }
    var photoModeApplied by remember { mutableStateOf(false) }
    LaunchedEffect(isGameRendering, featureSettings.photoModeEnabled) {
        if (isGameRendering && photoModeApplied != featureSettings.photoModeEnabled) {
            CallbackBridge.sendKeyPress(LwjglGlfwKeycode.GLFW_KEY_F1, true)
            CallbackBridge.sendKeyPress(LwjglGlfwKeycode.GLFW_KEY_F1, false)
            photoModeApplied = featureSettings.photoModeEnabled
        }
    }
''',
    "Minecraft F1 HUD integration for Photo Mode"
)
game = once(
    game,
    'Os.setenv("ALSOFT_DRIVERS", "opensl", true)',
    'Os.setenv("ALSOFT_DRIVERS", "aaudio,opensl", true)\n                Os.setenv("ALSOFT_LOGLEVEL", "2", true)',
    "OpenAL AAudio with OpenSL fallback"
)
write("GameActivity.kt", game)

# 10) Use MobileGlues on the Galaxy A16 for supported Minecraft releases when Auto is selected.
# This avoids the known Mali/Krypton incompatibility path without overriding a player's manual choice.
renderer = read("core/renderer/NuxRendererRegistry.kt")
renderer = add_import(renderer, "android.os.Build")
renderer = once(
    renderer,
    '        if (selectedId.equals("auto", ignoreCase = true)) {\n            val isModernMc = isModernMinecraft(mcVersion)\n',
    '''        if (selectedId.equals("auto", ignoreCase = true)) {
            val isModernMc = isModernMinecraft(mcVersion)
            val model = Build.MODEL.orEmpty()
            val device = Build.DEVICE.orEmpty()
            val isGalaxyA16 = model.startsWith("SM-A165", ignoreCase = true) ||
                model.startsWith("SM-A166", ignoreCase = true) ||
                device.contains("a16", ignoreCase = true)
            val versionParts = mcVersion.split(".")
            val minor = versionParts.getOrNull(1)?.toIntOrNull() ?: 0
            val patch = versionParts.getOrNull(2)?.takeWhile { it.isDigit() }?.toIntOrNull() ?: 0
            val mobileGluesSupported = minor in 17..20 || (minor == 21 && patch <= 1)
            if (isGalaxyA16 && mobileGluesSupported && hasMobileGlues) {
                return RENDERER_MOBILEGLUES
            }
''',
    "Galaxy A16 automatic renderer compatibility"
)
write("core/renderer/NuxRendererRegistry.kt", renderer)

# 11) Improve download metrics. If the downloader's instantaneous byte-rate sample is zero,
# derive a rolling rate from the actual byte counter so ETA/speed still appear during parallel downloads.
downloadDialog = read("ui/dialogs/NuxDownloadProgressDialog.kt")
downloadDialog = add_import(downloadDialog, "android.os.SystemClock")
downloadDialog = add_import(downloadDialog, "androidx.compose.runtime.mutableLongStateOf")
downloadDialog = once(
    downloadDialog,
    '    val fraction = progress.coerceIn(0f, 1f)\n',
    '''    val fraction = progress.coerceIn(0f, 1f)
    var sampleBaseBytes by remember(bytesTotal) { mutableLongStateOf(bytesRead) }
    var sampleBaseTime by remember(bytesTotal) { mutableLongStateOf(SystemClock.elapsedRealtime()) }
    var sampledSpeed by remember(bytesTotal) { mutableLongStateOf(0L) }
    LaunchedEffect(bytesRead, bytesTotal, isPaused) {
        val now = SystemClock.elapsedRealtime()
        if (isPaused) {
            sampleBaseBytes = bytesRead
            sampleBaseTime = now
            sampledSpeed = 0L
        } else {
            val elapsed = now - sampleBaseTime
            if (elapsed >= 350L) {
                val delta = (bytesRead - sampleBaseBytes).coerceAtLeast(0L)
                sampledSpeed = if (delta > 0L) delta * 1000L / elapsed else 0L
                sampleBaseBytes = bytesRead
                sampleBaseTime = now
            }
        }
    }
    val effectiveSpeed = if (bytesPerSecond > 0L) bytesPerSecond else sampledSpeed
''',
    "rolling download speed sample"
)
downloadDialog = once(
    downloadDialog,
    'val speedText = if (bytesPerSecond > 0L) {\n        String.format(Locale.US, "%.1f MB/s", bytesPerSecond / (1024f * 1024f))',
    'val speedText = if (effectiveSpeed > 0L) {\n        String.format(Locale.US, "%.1f MB/s", effectiveSpeed / (1024f * 1024f))',
    "display real measured download speed"
)
downloadDialog = once(
    downloadDialog,
    'val etaText = if (hasByteTotal && bytesPerSecond > 0L && bytesTotal > bytesRead) {\n        val seconds = ceil((bytesTotal - bytesRead).toDouble() / bytesPerSecond.toDouble()).toLong()',
    'val etaText = if (hasByteTotal && effectiveSpeed > 0L && bytesTotal > bytesRead) {\n        val seconds = ceil((bytesTotal - bytesRead).toDouble() / effectiveSpeed.toDouble()).toLong()',
    "display remaining download time from rolling speed"
)
write("ui/dialogs/NuxDownloadProgressDialog.kt", downloadDialog)

# 12) First-run tutorial: current controls, the new Restore action and compact landscape-safe layout.
guide = read("ui/screens/BLSpotlightGuide.kt")
guide = add_import(guide, "androidx.compose.foundation.rememberScrollState")
guide = add_import(guide, "androidx.compose.foundation.verticalScroll")
guide = guide.replace(
    "Одна кнопка с тремя полосками открывает все разделы клиента. На главной нет пункта «Главная», а внутри разделов он появляется для быстрого возврата.",
    "Меню с тремя полосками находится справа сверху и открывает разделы клиента. Кнопка «Аккаунт» теперь слева сверху."
)
guide = guide.replace(
    "Здесь указан твой игровой профиль. Нажми «АККАУНТЫ», чтобы добавить новый профиль или сменить текущий.",
    "Кнопка слева сверху открывает аккаунты: здесь можно добавить профиль или сменить текущий."
)
restore_step = '''        BLGuideStep(
            "restore",
            "ВОССТАНОВИТЬ ИГРУ",
            "Кнопка проверяет игровые файлы по официальным контрольным суммам, удаляет повреждённые и скачивает недостающие."
        ),
'''
if '"restore",' not in guide:
    guide = once(
        guide,
        '        BLGuideStep(\n            "play",',
        restore_step + '        BLGuideStep(\n            "play",',
        "add Restore tutorial step"
    )
guide = guide.replace(
    "При первой установке кнопка скачает нужные файлы. Когда игра готова, эта же кнопка запускает Minecraft.",
    "Кнопка запускает выбранную версию Minecraft. Если файлы повреждены или отсутствуют, используй «Восстановить игру»."
)
guide = once(
    guide,
    '.padding(horizontal = 16.dp, vertical = 13.dp),\n            verticalArrangement = Arrangement.spacedBy(9.dp)',
    '.padding(horizontal = 16.dp, vertical = 13.dp)\n                .heightIn(max = (maxHeight - 20.dp).coerceAtLeast(140.dp))\n                .verticalScroll(rememberScrollState()),\n            verticalArrangement = Arrangement.spacedBy(7.dp)',
    "landscape-safe scrollable tutorial panel"
)
write("ui/screens/BLSpotlightGuide.kt", guide)

# 13) Most NuxButton call sites inherited the white accent as their default fill. Default them
# to dark glass; explicit primary/selected buttons keep their authored accent colors and actions.
components = read("ui/components/NuxComponents.kt")
components = once(
    components,
    '    backgroundColor: Color = NuxColors.ForestGreen,',
    '    backgroundColor: Color = NuxColors.SurfaceElevated,',
    "dark-glass default for secondary buttons"
)
write("ui/components/NuxComponents.kt", components)

# 14) Structural verification: stop the build if a requested integration was only partially patched.
checks = {
    "ui/screens/BLHomeScene.kt": (
        'Alignment.TopStart', 'Alignment.TopEnd', 'onRestoreGame', 'capture("restore"',
        'label = "Восстановить игру"'
    ),
    "ui/screens/DashboardScreen.kt": (
        "fun restoreInstance(inst: Instance)", "verifyAndRepairInstance(inst)",
        "onRestoreGame = { selectedInstance?.let { restoreInstance(it) } }",
        "onNavigateBack = { currentTab = \"settings\" }"
    ),
    "core/download/MinecraftDownloader.kt": (
        "suspend fun verifyAndRepairInstance(", "MessageDigest.getInstance(\"SHA-1\")",
        "assetIndex.sha1", "detail.downloads?.client?.sha1"
    ),
    "core/settings/BLFeaturePrefs.kt": (
        "cpuMonitorEnabled", "cpsScalePercent", "keysScalePercent", "networkScalePercent"
    ),
    "ui/control/BLFeaturesOverlay.kt": ("cpsScale", "keysScale", "networkScale"),
    "ui/screens/BLFeaturesScreen.kt": ("CPU Monitor", "cpsScale", "keysScale", "networkScale"),
    "ui/control/BLCpuMonitorOverlay.kt": ("widthDp: Int = 226", "featurePrefs.cpuMonitorEnabled"),
    "ui/control/ControlOverlay.kt": (
        "widthDp = btn.widthDp", "featurePrefs.cpuMonitorEnabled",
        "!featurePrefs.photoModeEnabled && controlsVisible"
    ),
    "ui/screens/ControlButtonDialog.kt": ("Ширина CPU-монитора:", "Высота CPU-монитора:"),
    "GameActivity.kt": ("GLFW_KEY_F1", "aaudio,opensl"),
    "core/renderer/NuxRendererRegistry.kt": ("isGalaxyA16", "mobileGluesSupported"),
    "ui/dialogs/NuxDownloadProgressDialog.kt": ("effectiveSpeed", "sampledSpeed"),
    "ui/screens/BLSpotlightGuide.kt": ('"restore",', "verticalScroll(rememberScrollState())"),
    "ui/components/NuxComponents.kt": ("backgroundColor: Color = NuxColors.SurfaceElevated",)
}
for rel, tokens in checks.items():
    text = read(rel)
    for token in tokens:
        if token not in text:
            raise SystemExit("1.0.50 source verification failed in " + rel + ": missing " + token)

if "BLNavigationMenu(" in dashboard:
    raise SystemExit("A duplicate global section menu is still present in DashboardScreen.")
if "versionCode = 1000050" not in gradle or "BL-CLIENT TEST 1.0.50" not in strings:
    raise SystemExit("1.0.50 TEST package identity is inconsistent.")
if 'applicationId = "com.bountygaming.blclient.test"' not in gradle:
    raise SystemExit("1.0.50 must remain a side-by-side TEST application.")
if not (adaptive_dir / "bl_client_launcher_icon.xml").read_text(encoding="utf-8").count("@drawable/bl_client_test_icon_foreground"):
    raise SystemExit("Android 8+ adaptive icon still does not point at the supplied red icon.")
if "FpsText(btn, place" in controlOverlay:
    raise SystemExit("The CPU system control is still rendering the old, non-resizable FPS text widget.")

print("BOUNTY CLIENT 1.0.50 TEST: single Home menu, Account left, Restore with SHA-1 repair, unique game version label, adjustable CPU/CPS/Keystrokes/Network HUD, functional Photo Mode F1 HUD toggle, A16 MobileGlues Auto selection, AAudio/OpenSL audio, live ETA/speed, red adaptive icon, dark secondary buttons and updated tutorial.")
