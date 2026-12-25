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
