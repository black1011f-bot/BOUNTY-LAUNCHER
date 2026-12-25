#!/usr/bin/env python3
"""BL-CLIENT 1.0.30: external content sources and local skin library."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = JAVA / rel
    if not path.is_file():
        raise SystemExit("Required BL-CLIENT source is missing: " + str(path))
    return path.read_text(encoding="utf-8")

def write(rel: str, data: str) -> None:
    path = JAVA / rel
    path.write_text(data, encoding="utf-8")

def once(src: str, old: str, new: str, label: str) -> str:
    count = src.count(old)
    if count == 0 and new in src:
        return src
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one source anchor, found {count}")
    return src.replace(old, new, 1)

# --- Mods: add direct links to Planet Minecraft and Minecraft Inside ---------------
mods_rel = "ui/screens/ModsScreen.kt"
mods = read(mods_rel)
if "import android.content.Intent" not in mods:
    mods = mods.replace(
        "package com.israadev.nuxlauncher.ui.screens\n",
        "package com.israadev.nuxlauncher.ui.screens\n\nimport android.content.Intent\n",
        1
    )
mods_anchor = "        if (selectedInstance == null) {\n            ModsMessage("
mods_row = """        // External community libraries. Files downloaded there can be imported with the
        // existing local-content picker; the websites are never treated as trusted installers.
        if (mainMode == "browse" && !worldsTab) {
            val externalSites = when (activeType) {
                "mods" -> listOf(
                    "PLANET MINECRAFT" to "https://www.planetminecraft.com/mods/",
                    "MINECRAFT INSIDE" to "https://minecraft-inside.ru/mods/"
                )
                "resourcepacks" -> listOf(
                    "PLANET MINECRAFT" to "https://www.planetminecraft.com/texture-packs/",
                    "MINECRAFT INSIDE" to "https://minecraft-inside.ru/resource-packs/"
                )
                "shaderpacks" -> listOf(
                    "PLANET MINECRAFT" to "https://www.planetminecraft.com/resources/",
                    "MINECRAFT INSIDE" to "https://minecraft-inside.ru/shaders/"
                )
                "modpacks" -> listOf(
                    "PLANET MINECRAFT" to "https://www.planetminecraft.com/resources/",
                    "MINECRAFT INSIDE" to "https://minecraft-inside.ru/modpacks/"
                )
                "datapacks" -> listOf(
                    "PLANET MINECRAFT" to "https://www.planetminecraft.com/resources/",
                    "MINECRAFT INSIDE" to "https://minecraft-inside.ru/data-packs/"
                )
                else -> emptyList()
            }
            if (externalSites.isNotEmpty()) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .horizontalScroll(rememberScrollState())
                        .padding(bottom = 8.dp),
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    externalSites.forEach { (label, url) ->
                        Box(
                            modifier = Modifier
                                .clip(RoundedCornerShape(14.dp))
                                .background(Color(0x441A2029))
                                .border(1.dp, Color.White.copy(alpha = 0.18f), RoundedCornerShape(14.dp))
                                .clickable {
                                    runCatching {
                                        context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)))
                                    }.onFailure {
                                        Toast.makeText(context, "Не удалось открыть сайт", Toast.LENGTH_SHORT).show()
                                    }
                                }
                                .padding(horizontal = 13.dp, vertical = 9.dp)
                        ) {
                            Text(
                                text = label,
                                color = Color.White,
                                fontSize = 10.sp,
                                fontWeight = FontWeight.Bold,
                                maxLines = 1
                            )
                        }
                    }
                }
            }
        }

"""
mods = once(mods, mods_anchor, mods_row + mods_anchor, "insert external community websites")
write(mods_rel, mods)

# --- SkinUtils: persistent library of validated local PNG skins ---------------------
skin_rel = "core/skin/SkinUtils.kt"
skin = read(skin_rel)
library_helpers = """    /** Persistent local skin library shared by all accounts on this device. */
    fun getSkinLibraryDir(context: Context): File {
        val dir = File(getSkinsDir(context), "library")
        if (!dir.exists()) dir.mkdirs()
        return dir
    }

    fun listSkinLibraryFiles(context: Context): List<File> =
        getSkinLibraryDir(context).listFiles()
            ?.filter { it.isFile && it.extension.equals("png", ignoreCase = true) && it.length() > 0L }
            ?.sortedBy { it.name.lowercase() }
            ?: emptyList()

    suspend fun saveSkinToLibraryFromUri(context: Context, uri: Uri): Result<File> =
        withContext(Dispatchers.IO) {
            runCatching {
                val dir = getSkinLibraryDir(context)
                val stamp = System.currentTimeMillis()
                val temp = File(dir, ".skin-import-$stamp.tmp")
                context.contentResolver.openInputStream(uri)?.use { input ->
                    FileOutputStream(temp).use { output -> input.copyTo(output) }
                } ?: throw Exception("Не удалось прочитать файл скина.")
                if (!validateSkinFile(temp)) {
                    temp.delete()
                    throw Exception("Неверный размер скина. Нужен PNG 64×64 или 64×32.")
                }
                val target = File(dir, "skin-$stamp.png")
                if (!temp.renameTo(target)) {
                    temp.copyTo(target, overwrite = true)
                    temp.delete()
                }
                target
            }
        }

    suspend fun copySkinFromLibraryToAccount(
        context: Context,
        accountId: String,
        libraryFile: File
    ): Result<File> = withContext(Dispatchers.IO) {
        runCatching {
            if (!libraryFile.isFile || !validateSkinFile(libraryFile)) {
                throw Exception("Выбранный скин повреждён или имеет неверный размер.")
            }
            val target = getSkinFileForAccount(context, accountId)
            libraryFile.copyTo(target, overwrite = true)
            invalidateHeadCache(accountId)
            target
        }
    }

"""
skin_anchor = "    suspend fun importSkinFromUri(context: Context, accountId: String, uri: Uri): Result<File> ="
skin = once(skin, skin_anchor, library_helpers + skin_anchor, "add shared skin library helpers")
write(skin_rel, skin)

# --- Wardrobe: library tab, validated import, selection and website shortcuts --------
wardrobe_rel = "ui/dialogs/NuxWardrobeDialog.kt"
wardrobe = read(wardrobe_rel)
if "import android.content.Intent" not in wardrobe:
    wardrobe = wardrobe.replace(
        "import android.net.Uri\n",
        "import android.net.Uri\nimport android.content.Intent\n",
        1
    )
wardrobe = once(
    wardrobe,
    '    var activeTab by remember { mutableStateOf("skin") }',
    '    var activeTab by remember { mutableStateOf("skin") }\n    var skinLibraryFiles by remember { mutableStateOf(SkinUtils.listSkinLibraryFiles(context)) }',
    "add skin library tab state"
)

picker_anchor = """    val capePickerLauncher = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri: Uri? ->"""
library_picker = """    val skinLibraryPickerLauncher = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri: Uri? ->
        if (uri != null) {
            scope.launch {
                isProcessing = true
                statusMessage = "Импортируем скин в локальную библиотеку..."
                SkinUtils.saveSkinToLibraryFromUri(context, uri).fold(
                    onSuccess = { file ->
                        skinLibraryFiles = SkinUtils.listSkinLibraryFiles(context)
                        statusMessage = "Скин добавлен в «Мои скины». Выбери его для применения."
                    },
                    onFailure = { error ->
                        statusMessage = error.message ?: "Не удалось импортировать скин."
                    }
                )
                isProcessing = false
            }
        }
    }

    val openSkinWebsite: (String) -> Unit = { url ->
        runCatching {
            context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)))
        }.onFailure {
            Toast.makeText(context, "Не удалось открыть сайт со скинами.", Toast.LENGTH_SHORT).show()
        }
    }

"""
wardrobe = once(wardrobe, picker_anchor, library_picker + picker_anchor, "add validated skin-library picker")
tabs_old = """            AmberChoicePill(
                text = "JUBAH / CAPE",
                selected = activeTab == "cape",
                onClick = { activeTab = "cape" },
                modifier = Modifier.weight(1f)
            )"""
tabs_new = tabs_old + """
            AmberChoicePill(
                text = "МОИ СКИНЫ",
                selected = activeTab == "library",
                onClick = {
                    skinLibraryFiles = SkinUtils.listSkinLibraryFiles(context)
                    activeTab = "library"
                },
                modifier = Modifier.weight(1f)
            )"""
wardrobe = once(wardrobe, tabs_old, tabs_new, "add My Skins tab")
cape_branch = """        } else {
            // ============================ TAB JUBAH ============================"""
library_branch = """        } else if (activeTab == "library") {
            AmberPanel {
                AmberPageLabel("ЛОКАЛЬНАЯ БИБЛИОТЕКА СКИНОВ")
                AmberActionButton(
                    text = "ИМПОРТИРОВАТЬ PNG В МОИ СКИНЫ",
                    onClick = { skinLibraryPickerLauncher.launch("image/png") },
                    icon = Icons.Outlined.UploadFile,
                    modifier = Modifier.fillMaxWidth(),
                    loading = isProcessing
                )
                Spacer(modifier = Modifier.height(8.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                    AmberActionButton(
                        text = "PLANET MINECRAFT",
                        onClick = { openSkinWebsite("https://www.planetminecraft.com/skins/") },
                        filled = false,
                        modifier = Modifier.weight(1f)
                    )
                    AmberActionButton(
                        text = "MINECRAFT INSIDE",
                        onClick = { openSkinWebsite("https://minecraft-inside.ru/skins/") },
                        filled = false,
                        modifier = Modifier.weight(1f)
                    )
                }
                Spacer(modifier = Modifier.height(10.dp))
                if (skinLibraryFiles.isEmpty()) {
                    Text(
                        text = "Здесь появятся скины PNG, которые ты импортируешь с устройства.",
                        color = AmberUi.TextDim,
                        fontSize = 12.sp,
                        lineHeight = 17.sp
                    )
                } else {
                    skinLibraryFiles.forEach { libraryFile ->
                        val isCurrent = currentSkinFile?.absolutePath == libraryFile.absolutePath
                        WardrobeOption(
                            selected = isCurrent,
                            tint = AmberUi.AccentSoft,
                            onClick = {
                                scope.launch {
                                    isProcessing = true
                                    statusMessage = "Применяем выбранный скин..."
                                    SkinUtils.copySkinFromLibraryToAccount(context, account.id, libraryFile).fold(
                                        onSuccess = { accountFile ->
                                            currentSkinFile = accountFile
                                            isSkinFileChanged = true
                                            val slim = SkinUtils.isSlimModel(accountFile)
                                            selectedModel = if (slim) "slim" else "classic"
                                            playerSkin.loadAccount(
                                                account,
                                                customSkinFile = accountFile,
                                                customCapeFile = previewCape(),
                                                modelOverride = selectedModel,
                                                explicitCape = isMicrosoft
                                            )
                                            playerSkin.loadSkin(accountFile, selectedModel)
                                            statusMessage = "Скин выбран. Нажми «Сохранить», чтобы применить к аккаунту."
                                        },
                                        onFailure = { error ->
                                            statusMessage = error.message ?: "Не удалось применить скин."
                                        }
                                    )
                                    isProcessing = false
                                }
                            }
                        ) {
                            Text(
                                text = libraryFile.nameWithoutExtension,
                                color = AmberUi.Text,
                                fontSize = 12.sp,
                                fontWeight = FontWeight.SemiBold,
                                modifier = Modifier.weight(1f),
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                            if (isCurrent) AmberTag("ВЫБРАН")
                        }
                    }
                }
            }
        } else {
            // ============================ TAB JUBAH ============================"""
wardrobe = once(wardrobe, cape_branch, library_branch, "insert My Skins library screen")
write(wardrobe_rel, wardrobe)

# Ensure the new UI and library methods are connected.
if "saveSkinToLibraryFromUri" not in wardrobe or "copySkinFromLibraryToAccount" not in wardrobe:
    raise SystemExit("The Accounts screen skin library integration is incomplete.")
if "planetminecraft.com/mods/" not in mods or "minecraft-inside.ru/resource-packs/" not in mods:
    raise SystemExit("External mod/resource-pack websites were not connected.")
print("BL-CLIENT 1.0.30: Planet Minecraft, Minecraft Inside and a validated local skin library integrated.")


# --- 1.0.30 hardening: make the final generated Chrome source deterministic ---------
# Earlier patch stages could leave a stale icon-based navigation file in the pinned
# submodule. Re-copy the current BL-owned source as the LAST step before compilation.
const_chrome_source = ROOT / "BL-CLIENT-ANDROID/BLLauncherChrome.kt"
const_chrome_target = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/BLLauncherChrome.kt"
if not const_chrome_source.is_file():
    raise SystemExit("BL-CLIENT navigation source is missing.")
chrome_text = const_chrome_source.read_text(encoding="utf-8")
if "item.icon" in chrome_text:
    raise SystemExit("Stale icon-based BL navigation source detected; refusing to compile.")
const_chrome_target.parent.mkdir(parents=True, exist_ok=True)
const_chrome_target.write_text(chrome_text, encoding="utf-8")
if "item.icon" in const_chrome_target.read_text(encoding="utf-8"):
    raise SystemExit("The generated BLLauncherChrome.kt still contains item.icon.")

# --- Real whole-device CPU telemetry beside the native in-game FPS counter ------------
game_activity = read("GameActivity.kt")
cpu_meter = r"""
/**
 * Whole-device CPU usage from Linux /proc/stat. The aggregate "cpu" row includes
 * every online core; this is system CPU load, not a fabricated FPS-derived value.
 */
private object BLSystemCpuMeter {
    private data class Snapshot(val total: Long, val idle: Long)
    @Volatile private var previous: Snapshot? = null

    @Synchronized
    fun samplePercent(): Int? {
        return try {
            val line = java.io.File("/proc/stat").bufferedReader().use { it.readLine() } ?: return null
            if (!line.startsWith("cpu ")) return null
            val counters = line.trim().split(Regex("\\s+")).drop(1).mapNotNull { it.toLongOrNull() }
            if (counters.size < 4) return null
            val idle = counters[3] + counters.getOrElse(4) { 0L }
            val total = counters.fold(0L) { acc, value -> acc + value }
            val current = Snapshot(total, idle)
            val old = previous
            previous = current
            if (old == null) return null
            val totalDelta = current.total - old.total
            val idleDelta = current.idle - old.idle
            if (totalDelta <= 0L) return null
            val busyDelta = (totalDelta - idleDelta).coerceIn(0L, totalDelta)
            ((busyDelta * 100.0) / totalDelta).toInt().coerceIn(0, 100)
        } catch (_: Throwable) {
            null
        }
    }

    fun onlineCoreCount(): Int = Runtime.getRuntime().availableProcessors().coerceAtLeast(1)
}

"""
cpu_anchor = "private fun buildRamReadout(context: Context): Pair<String, Boolean> {"
if "private object BLSystemCpuMeter" not in game_activity:
    game_activity = once(game_activity, cpu_anchor, cpu_meter + cpu_anchor, "insert real whole-device CPU meter")
old_ram_text = 'val text = String.format(java.util.Locale.ROOT, "RAM %.1f/%.1f GB", usedGb, totalGb)'
new_ram_text = r'''val cpuPercent = BLSystemCpuMeter.samplePercent()
            val cpuText = cpuPercent?.let {
                "CPU $it% · \${BLSystemCpuMeter.onlineCoreCount()} ядер"
            } ?: "CPU — · \${BLSystemCpuMeter.onlineCoreCount()} ядер"
            val ramText = String.format(java.util.Locale.ROOT, "RAM %.1f/%.1f GB", usedGb, totalGb)
            val text = "$cpuText  |  $ramText"'''
if old_ram_text in game_activity:
    game_activity = once(game_activity, old_ram_text, new_ram_text, "show measured CPU alongside RAM in FPS HUD")
elif "CPU $it%" not in game_activity:
    raise SystemExit("Could not locate the FPS HUD RAM readout to attach real CPU telemetry.")

# --- Modded launch resilience: quarantine only structurally corrupt JAR files ----------
# A corrupt downloaded archive can prevent Fabric/Forge from starting. Preserve it as
# .jar.disabled (the existing mod manager can re-enable it); never remove user content.
mod_guard = r"""
private fun quarantineCorruptBlModJars(gameDir: java.io.File): List<String> {
    val modsDir = java.io.File(gameDir, "mods")
    val jars = modsDir.listFiles { file ->
        file.isFile && file.name.endsWith(".jar", ignoreCase = true)
    } ?: return emptyList()
    val quarantined = ArrayList<String>()
    for (jar in jars) {
        val validArchive = try {
            java.util.zip.ZipFile(jar).use { zip -> zip.entries().hasMoreElements() }
        } catch (_: Throwable) {
            false
        }
        if (!validArchive) {
            val disabled = java.io.File(modsDir, jar.name + ".disabled")
            if (!disabled.exists() && jar.renameTo(disabled)) quarantined.add(jar.name)
        }
    }
    return quarantined
}

"""
class_anchor = "class GameActivity : ComponentActivity(), SurfaceHolder.Callback {"
if "private fun quarantineCorruptBlModJars" not in game_activity:
    game_activity = once(game_activity, class_anchor, mod_guard + class_anchor, "add reversible corrupt-mod archive check")

mods_anchor = 'installedMods = intent.getStringArrayListExtra(EXTRA_INSTALLED_MODS) ?: CrashManager.getInstalledMods(gameDirPath)'
mods_call = mods_anchor + r'''
        val quarantinedModJars = quarantineCorruptBlModJars(java.io.File(gameDirPath))
        if (quarantinedModJars.isNotEmpty()) {
            installedMods = CrashManager.getInstalledMods(gameDirPath)
            LoggerBridge.append("▷ [Mods] Повреждённые JAR временно отключены: \${quarantinedModJars.joinToString(", ")}")
        }
        val activeModJarCount = java.io.File(gameDirPath, "mods")
            .listFiles { file -> file.isFile && file.name.endsWith(".jar", ignoreCase = true) }
            ?.size ?: 0
        LoggerBridge.append("▷ [Mods] Активных JAR перед запуском: $activeModJarCount")'''
if "quarantineCorruptBlModJars(java.io.File(gameDirPath))" not in game_activity:
    game_activity = once(game_activity, mods_anchor, mods_call, "validate downloaded mod archives before launch")

# For large mod sets, don't reserve the entire maximum heap at JVM startup. Keep Xmx
# unchanged (so mod-heavy worlds retain the configured memory) but start with a smaller
# Xms and let the JVM grow only when needed. Explicit user Xms settings remain respected.
heap_anchor = "                // Mode Serial dengan heap kecil: code cache JIT dikecilkan (cara Battly). Heap sudah final di sini."
heap_migration = r'''                val activeModsForHeap = installedMods.count { it.endsWith(".jar", ignoreCase = true) }
                if (activeModsForHeap >= 12 && activeSettings.initialHeapMb <= 256) {
                    val moddedInitialHeapMb = minOf(heapMaxMb, maxOf(768, minOf(1536, heapMaxMb / 2)))
                    if (heapInitMb > moddedInitialHeapMb) {
                        LoggerBridge.append("▷ [JVM] Модпак ($activeModsForHeap JAR): начальная память снижена до $moddedInitialHeapMb MB; максимум остаётся $heapMaxMb MB")
                        heapInitMb = moddedInitialHeapMb
                    }
                }
'''
if "val activeModsForHeap = installedMods.count" not in game_activity:
    game_activity = once(game_activity, heap_anchor, heap_migration + heap_anchor, "use gradual heap reservation for mod-heavy launches")

write("GameActivity.kt", game_activity)
print("BL-CLIENT 1.0.30 hardening: deterministic navigation source, real aggregate CPU HUD, corrupt-mod quarantine and modded JVM startup tuning applied.")
