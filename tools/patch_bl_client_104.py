#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.3: redesigned Mods workspace and personal add-on library."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("1.0.3 required source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, value: str) -> None:
    path = APP / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")

def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)

mods_rel = JAVA + "/ui/screens/ModsScreen.kt"
mods = read(mods_rel)

# A. A third source opens a real local library mode instead of pretending to be an online catalogue.
mods = once(mods,
'''    val mainMode = if (mode == ModsMode.MANAGE) "installed" else "browse"''',
'''    val mainMode = if (mode == ModsMode.MANAGE) "installed" else "browse"
    var ownContentMode by remember { mutableStateOf(false) }
    val showInstalledContent = mainMode == "installed" || ownContentMode
    val showRemoteCatalog = mainMode == "browse" && !ownContentMode''',
"personal content mode state")

mods = once(mods,
'''    val modUpdateVisible = mainMode == "installed" && activeType == "mods" && !rustInstance && selectedInstance != null''',
'''    val modUpdateVisible = showInstalledContent && activeType == "mods" && !rustInstance && selectedInstance != null''',
"mod update bar in personal library")

mods = once(mods,
'''    fun performSearch(page: Int = 1) {
        val inst = selectedInstance ?: return''',
'''    fun performSearch(page: Int = 1) {
        if (ownContentMode) return
        val inst = selectedInstance ?: return''',
"prevent remote search in personal library")

mods = once(mods,
'''    LaunchedEffect(selectedInstance, activeType, mainMode, selectedWorld, filterByGameVersion, filterByLoader, selectedSort, browseSource, rustSource) {
        if (selectedInstance != null) {
            reloadWorlds()
            reloadInstalled()
            if (mainMode == "browse") {
                performSearch(1)
            }
        }
    }''',
'''    LaunchedEffect(selectedInstance, activeType, mainMode, ownContentMode, selectedWorld, filterByGameVersion, filterByLoader, selectedSort, browseSource, rustSource) {
        if (selectedInstance != null) {
            reloadWorlds()
            reloadInstalled()
            if (showRemoteCatalog) {
                performSearch(1)
            }
        }
    }''',
"reload content without a remote search")

# B. Show Modrinth, CurseForge and the user's own files side by side.
mods = once(mods,
'''            AmberNavPill(
                active = "mods",
                activeLabel = modsTypeShortLabel(activeType),
                activeIcon = if (mainMode == "installed") Icons.Outlined.Inventory2 else Icons.Outlined.FileDownload,
                onBack = onNavigateBack,
                onMods = {},
                onAccounts = onOpenAccounts,
                onSettings = onOpenSettings
            )
            if (mainMode == "browse") {
                if (!rustInstance && !worldsTab) ModsSourcePill(
                    selectedSource = browseSource,
                    onSelect = { src ->
                        if (src != browseSource) {
                            if (src == NuxModManager.SOURCE_CURSEFORGE && !CurseForgeApi.isConfigured()) {
                                // Belum ada kunci API: minta pengguna mengisinya dulu
                                showKeyDialog = true
                            } else {
                                browseSource = src
                                selectedCategory = "Semua"
                                selectedSort = "relevance"
                                currentPage = 1
                            }
                        }
                    }
                ) else if (rustInstance && !rustMods) {
                    // Shader dan resource pack mesin Rust: katalog Horizon atau Modrinth (mod hanya dari Horizon)
                    RustSourcePill(
                        selectedSource = rustSource,
                        onSelect = { src ->
                            if (src != rustSource) {
                                rustSource = src
                                selectedCategory = "Semua"
                                selectedSort = "relevance"
                                currentPage = 1
                            }
                        }
                    )
                }
            } else {
                ModsActionPill(
                    onAdd = { onOpenBrowse(activeType) },
                    onImport = {
                        if (selectedInstance == null) {
                            Toast.makeText(context, "Pilih instance terlebih dahulu!", Toast.LENGTH_SHORT).show()
                        } else {
                            filePicker.launch(getMimeTypesForType(activeType, rustInstance))
                        }
                    }
                )
            }
            AmberSearchPill(
                value = if (mainMode == "browse") browseQuery else installedSearch,
                onValueChange = { if (mainMode == "browse") onQueryChanged(it) else installedSearch = it },
                placeholder = if (mainMode == "browse") modsSearchPlaceholder(activeType) else "Cari di ${installedItems.size} item...",
                modifier = Modifier.weight(1f)
            )''',
'''            AmberNavPill(
                active = "mods",
                activeLabel = modsTypeShortLabel(activeType),
                activeIcon = if (showInstalledContent) Icons.Outlined.Inventory2 else Icons.Outlined.FileDownload,
                onBack = onNavigateBack,
                onMods = {},
                onAccounts = onOpenAccounts,
                onSettings = onOpenSettings
            )
            if (mainMode == "browse") {
                if (!rustInstance) ModsSourcePill(
                    selectedSource = if (worldsTab) NuxModManager.SOURCE_CURSEFORGE else browseSource,
                    localSelected = ownContentMode,
                    showModrinth = !worldsTab,
                    onOwnContent = {
                        ownContentMode = true
                        installedSearch = ""
                        searchHits = emptyList()
                        searchErrorMessage = null
                    },
                    onSelect = { src ->
                        if (src != browseSource || ownContentMode) {
                            if (src == NuxModManager.SOURCE_CURSEFORGE && !CurseForgeApi.isConfigured()) {
                                // CurseForge requires its official API key; no placeholder or scraped catalogue is used.
                                showKeyDialog = true
                            } else {
                                ownContentMode = false
                                browseSource = src
                                selectedCategory = "Semua"
                                selectedSort = "relevance"
                                currentPage = 1
                            }
                        }
                    }
                ) else if (!rustMods) {
                    RustSourcePill(
                        selectedSource = rustSource,
                        onSelect = { src ->
                            if (src != rustSource) {
                                rustSource = src
                                selectedCategory = "Semua"
                                selectedSort = "relevance"
                                currentPage = 1
                            }
                        }
                    )
                }
            } else {
                ModsActionPill(
                    onAdd = { onOpenBrowse(activeType) },
                    onImport = {
                        if (selectedInstance == null) {
                            Toast.makeText(context, "Pilih instance terlebih dahulu!", Toast.LENGTH_SHORT).show()
                        } else {
                            filePicker.launch(getMimeTypesForType(activeType, rustInstance))
                        }
                    }
                )
            }
            AmberSearchPill(
                value = if (showRemoteCatalog) browseQuery else installedSearch,
                onValueChange = { if (showRemoteCatalog) onQueryChanged(it) else installedSearch = it },
                placeholder = if (showRemoteCatalog) modsSearchPlaceholder(activeType) else "Поиск по ${installedItems.size} файлам...",
                modifier = Modifier.weight(1f)
            )''',
"three-source Mods header")

mods = once(mods,
'''                            if (mainMode == "installed" && !worldsTab) {''',
'''                            if (showInstalledContent && !worldsTab) {''',
"installed sort filter in personal library")

mods = once(mods,
'''                                showChevron = mainMode == "browse" && instances.size > 1,
                                onClick = { if (mainMode == "browse" && instances.size > 1) showInstanceMenu = true }''',
'''                                showChevron = showRemoteCatalog && instances.size > 1,
                                onClick = { if (showRemoteCatalog && instances.size > 1) showInstanceMenu = true }''',
"hide online instance selector in personal library")

mods = once(mods,
'''                            if (mainMode == "browse") {
                                // Kategori CurseForge berbeda dari Modrinth, jadi pilihan kategori hanya untuk Modrinth''',
'''                            if (showRemoteCatalog) {
                                // Kategori CurseForge berbeda dari Modrinth, jadi pilihan kategori hanya untuk Modrinth''',
"remote-only search filters")

# Add a native import action to the personal library toolbar.
mods = once(mods,
'''                                AmberFilterPill(
                                    label = "Urutkan",
                                    value = selectedSortLabel,
                                    onClick = { showSortMenu = true }
                                )
                            }
                        }
                    }
                }''',
'''                                AmberFilterPill(
                                    label = "Urutkan",
                                    value = selectedSortLabel,
                                    onClick = { showSortMenu = true }
                                )
                            }
                            if (ownContentMode) {
                                AmberPillButton(
                                    text = "Добавить файлы",
                                    icon = Icons.Outlined.FileUpload,
                                    onClick = {
                                        filePicker.launch(getMimeTypesForType(activeType, rustInstance))
                                    }
                                )
                            }
                        }
                    }
                }''',
"personal library import toolbar")

# C. Reuse existing validation, import, switches, updates and delete confirmation.
mods = once(mods,
'''                if (mainMode == "installed") {
                    val filteredInstalled = remember(installedItems, installedSearch, installedSort) {''',
'''                if (showInstalledContent) {
                    val filteredInstalled = remember(installedItems, installedSearch, installedSort) {''',
"render local list in personal content mode")

mods = once(mods,
'''                            title = if (activeType == "datapacks" && worlds.isEmpty())
                                "Belum ada world di instance ini. Buka game untuk membuat world terlebih dahulu."
                            else if (installedSearch.isBlank() && worldsTab)
                                "Belum ada world di instance ini. Unduh dari CurseForge atau impor file .zip."
                            else if (installedSearch.isBlank())
                                "Belum ada ${activeType} terpasang di instance ini"
                            else "Tidak ada item yang cocok",
                            actionLabel = if (worldsTab) "Jelajahi CurseForge" else "Jelajahi Modrinth",
                            onAction = { onOpenBrowse(activeType) }''',
'''                            title = if (ownContentMode) {
                                if (installedSearch.isBlank()) "Здесь пока нет своих файлов этого типа" else "Совпадений не найдено"
                            } else if (activeType == "datapacks" && worlds.isEmpty())
                                "Belum ada world di instance ini. Buka game untuk membuat world terlebih dahulu."
                            else if (installedSearch.isBlank() && worldsTab)
                                "Belum ada world di instance ini. Unduh dari CurseForge atau impor file .zip."
                            else if (installedSearch.isBlank())
                                "Belum ada ${activeType} terpasang di instance ini"
                            else "Tidak ada item yang cocok",
                            actionLabel = if (ownContentMode) "Добавить файлы" else if (worldsTab) "Jelajahi CurseForge" else "Jelajahi Modrinth",
                            onAction = {
                                if (ownContentMode) filePicker.launch(getMimeTypesForType(activeType, rustInstance))
                                else onOpenBrowse(activeType)
                            }''',
"empty personal content state")

mods = once(mods,
'''                if (CurseForgeApi.isConfigured()) {
                    if (browseSource != NuxModManager.SOURCE_CURSEFORGE && !worldsTab) {''',
'''                if (CurseForgeApi.isConfigured()) {
                    ownContentMode = false
                    if (browseSource != NuxModManager.SOURCE_CURSEFORGE && !worldsTab) {''',
"return from personal library after saving a CurseForge key")

# C2. Give every installed file a real information/actions card.
mods = once(mods,
'''    var itemToDelete by remember { mutableStateOf<InstalledModItem?>(null) }''',
'''    var itemToDelete by remember { mutableStateOf<InstalledModItem?>(null) }
    var selectedInstalledItem by remember { mutableStateOf<InstalledModItem?>(null) }''',
"installed item detail state")

mods = once(mods,
'''                                InstalledItemRow(
                                    item = item,
                                    deletable = !rustModItem || HorizonMods.removable(item),''',
'''                                InstalledItemRow(
                                    item = item,
                                    onDetails = { selectedInstalledItem = item },
                                    deletable = !rustModItem || HorizonMods.removable(item),''',
"open installed item detail card")

mods = once(mods,
'''    // Tombol ekspor (hanya untuk world); null = tidak ditampilkan
    onExport: (() -> Unit)? = null
) {''',
'''    // Tombol ekspor (hanya untuk world); null = tidak ditampilkan
    onExport: (() -> Unit)? = null,
    onDetails: () -> Unit = {}
) {''',
"installed item detail callback")

mods = once(mods,
'''        Spacer(modifier = Modifier.width(12.dp))

        Column(modifier = Modifier.weight(1f)) {
            Row(verticalAlignment = Alignment.CenterVertically) {''',
'''        Spacer(modifier = Modifier.width(12.dp))

        Column(modifier = Modifier.weight(1f).clickable { onDetails() }) {
            Row(verticalAlignment = Alignment.CenterVertically) {''',
"installed row opens details")

mods = once(mods,
'''                text = subtitle ?: updateText ?: "${item.filename} · ${formatBytes(item.sizeBytes)}",''',
'''                text = subtitle ?: updateText ?: item.description.takeIf { it.isNotBlank() } ?: "${item.filename} · ${formatBytes(item.sizeBytes)}",''',
"show installed mod description in list")

mods = once(mods,
'''/** Kartu hasil pencarian Modrinth: ikon, judul, deskripsi, label, tombol Pasang / Terpasang. */
@Composable
private fun ModrinthHitRow(''',
'''/** Kartu rincian file lokal: metadata yang dibaca dari file, status dan tindakan utama. */
@Composable
private fun InstalledAddonDetailDialog(
    item: InstalledModItem,
    showToggle: Boolean,
    onDismiss: () -> Unit,
    onToggle: () -> Unit,
    onDelete: () -> Unit
) {
    NuxDialog(
        onDismissRequest = onDismiss,
        modifier = Modifier.widthIn(max = 620.dp),
        compact = true
    ) {
        Column(
            modifier = Modifier.fillMaxWidth().padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                ModIcon(item = item, size = 58.dp, dimmed = !item.isEnabled)
                Spacer(modifier = Modifier.width(13.dp))
                Column(modifier = Modifier.weight(1f)) {
                    Text(
                        text = item.name,
                        color = AmberUi.Text,
                        fontSize = 18.sp,
                        fontWeight = FontWeight.Black,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis
                    )
                    Text(
                        text = if (item.isEnabled) "Включён" else "Отключён",
                        color = AmberUi.TextDim,
                        fontSize = 12.sp
                    )
                }
            }
            Text(
                text = item.description.takeIf { it.isNotBlank() } ?: "Описание внутри файла не найдено.",
                color = AmberUi.TextDim,
                fontSize = 13.sp,
                lineHeight = 18.sp
            )
            Text(
                text = "Файл: " + item.originalFilename,
                color = AmberUi.Text,
                fontSize = 12.sp
            )
            Text(
                text = "Версия: " + item.version.ifBlank { "не указана" } +
                    "  ·  Размер: " + formatBytes(item.sizeBytes),
                color = AmberUi.TextDim,
                fontSize = 12.sp
            )
            Text(
                text = "Тип: " + item.category,
                color = AmberUi.TextDim,
                fontSize = 12.sp
            )
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                if (showToggle) {
                    AmberPillButton(
                        text = if (item.isEnabled) "Отключить" else "Включить",
                        onClick = onToggle
                    )
                }
                AmberPillButton(
                    text = "Удалить",
                    filled = false,
                    onClick = onDelete
                )
                Spacer(modifier = Modifier.weight(1f))
                AmberPillButton(
                    text = "Закрыть",
                    filled = false,
                    onClick = onDismiss
                )
            }
        }
    }
}

/** Кartu hasil pencarian Modrinth: ikon, judul, deskripsi, label, tombol Pasang / Terpasang. */
@Composable
private fun ModrinthHitRow(''',
"installed item detail dialog")

mods = once(mods,
'''    // --- DETAIL PROYEK MODRINTH ---
    detailModalHit?.let { hit ->''',
'''    selectedInstalledItem?.let { item ->
        InstalledAddonDetailDialog(
            item = item,
            showToggle = !worldsTab,
            onDismiss = { selectedInstalledItem = null },
            onToggle = {
                selectedInstalledItem = null
                val inst = selectedInstance
                if (inst != null) scope.launch {
                    if (rustInstance) {
                        val enabling = !item.isEnabled
                        val picked = NuxModManager.toggleEngineItem(context, activeType, item, inst.loader)
                        val problem = picked.exceptionOrNull()
                        if (problem != null) {
                            Toast.makeText(context, problem.message ?: HorizonContent.MSG_SELECT, Toast.LENGTH_LONG).show()
                        } else if (enabling && activeType == HorizonContent.TYPE_MODS &&
                            item.filename == HorizonMods.VOICE_CHAT_ID &&
                            ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED
                        ) {
                            micPermission.launch(Manifest.permission.RECORD_AUDIO)
                        }
                    } else {
                        val targetWorld = if (activeType == "datapacks") selectedWorld else null
                        NuxModManager.toggleItemEnabled(context, inst, activeType, item, targetWorld)
                    }
                    reloadInstalled()
                }
            },
            onDelete = {
                selectedInstalledItem = null
                itemToDelete = item
            }
        )
    }

    // --- DETAIL PROYEK MODRINTH ---
    detailModalHit?.let { hit ->''',
"show installed item details")

# D. Add the third tab to the existing glass source control.
mods = once(mods,
'''private fun ModsSourcePill(
    selectedSource: String,
    onSelect: (String) -> Unit
) {''',
'''private fun ModsSourcePill(
    selectedSource: String,
    localSelected: Boolean,
    showModrinth: Boolean = true,
    onOwnContent: () -> Unit,
    onSelect: (String) -> Unit
) {''',
"source pill signature")

mods = once(mods,
'''        ModsSourceChip(
            selected = selectedSource == NuxModManager.SOURCE_MODRINTH,
            iconRes = com.israadev.nuxlauncher.R.drawable.ic_source_modrinth,
            iconSize = 20.dp,
            label = "Modrinth",
            onClick = { onSelect(NuxModManager.SOURCE_MODRINTH) }
        )
        ModsSourceChip(
            selected = selectedSource == NuxModManager.SOURCE_CURSEFORGE,
            iconRes = com.israadev.nuxlauncher.R.drawable.ic_source_curseforge,
            iconSize = 18.dp,
            label = "CurseForge",
            onClick = { onSelect(NuxModManager.SOURCE_CURSEFORGE) }
        )''',
'''        if (showModrinth) {
            ModsSourceChip(
                selected = selectedSource == NuxModManager.SOURCE_MODRINTH,
                iconRes = com.israadev.nuxlauncher.R.drawable.ic_source_modrinth,
                iconSize = 20.dp,
                label = "Modrinth",
                onClick = { onSelect(NuxModManager.SOURCE_MODRINTH) }
            )
        }
        ModsSourceChip(
            selected = selectedSource == NuxModManager.SOURCE_CURSEFORGE,
            iconRes = com.israadev.nuxlauncher.R.drawable.ic_source_curseforge,
            iconSize = 18.dp,
            label = "CurseForge",
            onClick = { onSelect(NuxModManager.SOURCE_CURSEFORGE) }
        )
        ModsSourceChip(
            selected = localSelected,
            iconRes = null,
            iconSize = 0.dp,
            label = "Свой контент",
            onClick = onOwnContent
        )''',
"third source chip")

required = (
    "localSelected = ownContentMode",
    'label = "Свой контент"',
    'text = "Добавить файлы"',
    "filePicker.launch(getMimeTypesForType(activeType, rustInstance))",
    "if (showInstalledContent)",
    "NuxModManager.toggleItemEnabled",
    "NuxModManager.deleteItem",
    "modUpdateVisible",
    "ModDetailDialog("
)
for token in required:
    if token not in mods:
        raise SystemExit("Mods 1.0.3 integration is incomplete: " + token)

write(mods_rel, mods)
print("BOUNTY CLIENT 1.0.3: Modrinth, CurseForge and personal content tabs; local import for .jar mods, texture/resource packs, shaders and modpacks; installed list, search, enable/disable, update and delete remain connected.")
