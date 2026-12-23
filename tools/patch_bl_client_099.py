#!/usr/bin/env python3
"""BOUNTY CLIENT 0.9.9: redesign the versions library and simplify Minecraft installation."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("0.9.9 required source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, value: str) -> None:
    path = APP / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")

# 1. Wire the Versions menu entry to the actual BOUNTY versions library.
dashboard_rel = JAVA + "/ui/screens/DashboardScreen.kt"
dashboard = read(dashboard_rel)
route_anchor = """                        when (currentTab) {
                            "mods" -> ModsScreen("""
route_replacement = """                        when (currentTab) {
                            "versions" -> BLVersionsPage(
                                instances = instances,
                                selectedId = selectedInstance?.id,
                                onSelect = { selected -> InstanceManager.selectInstance(selected) },
                                onCreate = { currentTab = "create_instance" },
                                onEdit = { selected ->
                                    InstanceManager.selectInstance(selected)
                                    showEditInstanceDialog = true
                                },
                                onPlay = { selected -> startInstance(selected) },
                                onDelete = { selected -> instanceToDelete = selected },
                                modifier = Modifier.fillMaxSize()
                            )
                            "mods" -> ModsScreen("""
if route_anchor in dashboard:
    dashboard = dashboard.replace(route_anchor, route_replacement, 1)
elif '"versions" -> BLVersionsPage(' not in dashboard:
    raise SystemExit("Dashboard Versions route insertion anchor was not found.")

# The old rail shortcut incorrectly opened the create-instance form; use the library now.
dashboard = dashboard.replace(
    'else -> currentTab = if (route == "versions") "create_instance" else route',
    'else -> currentTab = route'
)
write(dashboard_rel, dashboard)

# 2. Remove counts/statistics and the oversized create-build CTA from the versions library.
versions_rel = JAVA + "/ui/screens/BLInstalledVersions.kt"
versions = read(versions_rel)
start = versions.find("@Composable\nfun BLVersionsPage(")
end = versions.find("@Composable\nprivate fun BLVersionStat", start)
if start < 0 or end < 0:
    raise SystemExit("BLVersionsPage replacement boundaries were not found.")
new_page = "@Composable\nfun BLVersionsPage(\n    instances: List<Instance>,\n    selectedId: String?,\n    onSelect: (Instance) -> Unit,\n    onCreate: () -> Unit,\n    onEdit: (Instance) -> Unit,\n    onPlay: (Instance) -> Unit,\n    onDelete: (Instance) -> Unit,\n    modifier: Modifier = Modifier\n) {\n    var searchQuery by remember { mutableStateOf(\"\") }\n    var filter by remember { mutableStateOf(BLVersionFilter.ALL) }\n\n    val filteredInstances = remember(instances, searchQuery, filter, selectedId) {\n        instances\n            .filter { instance ->\n                val matchesSearch = searchQuery.isBlank() ||\n                    instance.name.contains(searchQuery, ignoreCase = true) ||\n                    instance.mcVersion.contains(searchQuery, ignoreCase = true) ||\n                    instance.loader.contains(searchQuery, ignoreCase = true)\n                val matchesFilter = when (filter) {\n                    BLVersionFilter.ALL -> true\n                    BLVersionFilter.INSTALLED -> instance.isDownloaded\n                    BLVersionFilter.PENDING -> !instance.isDownloaded\n                }\n                matchesSearch && matchesFilter\n            }\n            .sortedWith(\n                compareByDescending<Instance> { it.id == selectedId }\n                    .thenByDescending { it.isDownloaded }\n                    .thenBy { it.name.lowercase() }\n            )\n    }\n\n    Column(\n        modifier = modifier.fillMaxSize()\n            .background(BLVersionBg)\n            .padding(start = 16.dp, end = 16.dp, top = 14.dp, bottom = 8.dp),\n        verticalArrangement = Arrangement.spacedBy(10.dp)\n    ) {\n        Row(\n            modifier = Modifier.fillMaxWidth(),\n            horizontalArrangement = Arrangement.spacedBy(10.dp),\n            verticalAlignment = Alignment.CenterVertically\n        ) {\n            Column(\n                modifier = Modifier.weight(1f),\n                verticalArrangement = Arrangement.spacedBy(3.dp)\n            ) {\n                Text(\n                    \"ВЕРСИИ MINECRAFT JAVA\",\n                    color = BLVersionMuted,\n                    fontSize = 9.sp,\n                    fontWeight = FontWeight.Bold,\n                    letterSpacing = 1.05.sp\n                )\n                Text(\n                    \"Выбери версию Minecraft и загрузи\",\n                    color = BLVersionText,\n                    fontSize = 21.sp,\n                    lineHeight = 24.sp,\n                    fontWeight = FontWeight.ExtraBold,\n                    maxLines = 2,\n                    overflow = TextOverflow.Ellipsis\n                )\n            }\n            Button(\n                onClick = onCreate,\n                modifier = Modifier.height(40.dp).widthIn(min = 116.dp),\n                shape = RoundedCornerShape(12.dp),\n                colors = ButtonDefaults.buttonColors(\n                    containerColor = BLVersionButton,\n                    contentColor = Color(0xFF101317)\n                ),\n                contentPadding = PaddingValues(horizontal = 11.dp, vertical = 7.dp)\n            ) {\n                Text(\"Выбрать версию\", fontSize = 10.sp, fontWeight = FontWeight.ExtraBold, maxLines = 1)\n            }\n        }\n\n        BLVersionSearchField(\n            value = searchQuery,\n            onValueChange = { searchQuery = it },\n            placeholder = \"Название, версия или загрузчик\"\n        )\n\n        Row(\n            horizontalArrangement = Arrangement.spacedBy(7.dp),\n            modifier = Modifier.fillMaxWidth()\n        ) {\n            BLVersionFilterChip(\n                text = \"Все\",\n                selected = filter == BLVersionFilter.ALL,\n                modifier = Modifier.weight(1f),\n                onClick = { filter = BLVersionFilter.ALL }\n            )\n            BLVersionFilterChip(\n                text = \"Установленные\",\n                selected = filter == BLVersionFilter.INSTALLED,\n                modifier = Modifier.weight(1f),\n                onClick = { filter = BLVersionFilter.INSTALLED }\n            )\n            BLVersionFilterChip(\n                text = \"Не установлены\",\n                selected = filter == BLVersionFilter.PENDING,\n                modifier = Modifier.weight(1f),\n                onClick = { filter = BLVersionFilter.PENDING }\n            )\n        }\n\n        when {\n            filteredInstances.isEmpty() -> BLVersionsEmptyState(\n                title = if (instances.isEmpty()) \"Пока нет версий Minecraft\" else \"Ничего не найдено\",\n                message = if (instances.isEmpty()) {\n                    \"Выбери версию Minecraft, чтобы загрузить её в клиент.\"\n                } else {\n                    \"Измени поиск или выбери другой фильтр.\"\n                },\n                action = if (instances.isEmpty()) \"Выбрать версию\" else \"Сбросить фильтры\",\n                onAction = {\n                    if (instances.isEmpty()) {\n                        onCreate()\n                    } else {\n                        searchQuery = \"\"\n                        filter = BLVersionFilter.ALL\n                    }\n                },\n                modifier = Modifier.weight(1f)\n            )\n            else -> LazyColumn(\n                modifier = Modifier.weight(1f).fillMaxWidth(),\n                verticalArrangement = Arrangement.spacedBy(9.dp),\n                contentPadding = PaddingValues(bottom = 8.dp)\n            ) {\n                items(filteredInstances, key = { it.id }) { instance ->\n                    BLVersionCard(\n                        instance = instance,\n                        selected = instance.id == selectedId,\n                        onSelect = { onSelect(instance) },\n                        onEdit = { onEdit(instance) },\n                        onPlay = { onPlay(instance) },\n                        onDelete = { onDelete(instance) }\n                    )\n                }\n            }\n        }\n    }\n}\n\n"
versions = versions[:start] + new_page + versions[end:]

chip_start = versions.find("@Composable\nprivate fun BLVersionFilterChip(")
chip_end = versions.find("@Composable\nprivate fun BLVersionCard(", chip_start)
if chip_start < 0 or chip_end < 0:
    raise SystemExit("BLVersionFilterChip replacement boundaries were not found.")
new_chip = "@Composable\nprivate fun BLVersionFilterChip(\n    text: String,\n    selected: Boolean,\n    modifier: Modifier = Modifier,\n    onClick: () -> Unit\n) {\n    Surface(\n        modifier = modifier.height(34.dp).clickable(onClick = onClick),\n        color = if (selected) BLVersionButton else BLVersionPanel,\n        shape = RoundedCornerShape(10.dp),\n        border = BorderStroke(1.dp, if (selected) BLVersionButton else BLVersionLine)\n    ) {\n        Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {\n            Text(\n                text,\n                color = if (selected) Color(0xFF101317) else BLVersionMuted,\n                fontSize = 9.sp,\n                fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,\n                maxLines = 1,\n                overflow = TextOverflow.Ellipsis\n            )\n        }\n    }\n}\n\n"
versions = versions[:chip_start] + new_chip + versions[chip_end:]

versions = versions.replace(
    '"${instances.size} сборок готовы к выбору"',
    '"Выбери установленную версию Minecraft"'
)
versions = versions.replace(
    '"Сначала создай сборку и установи Minecraft."',
    '"Выбери версию Minecraft, чтобы загрузить её."'
)
versions = versions.replace('action = "Создать сборку"', 'action = "Выбрать версию"')
if "СБОРКИ" in versions or "СОЗДАТЬ НОВУЮ СБОРКУ" in versions:
    raise SystemExit("Old build counter or create-build label remains in versions page.")
if "Выбери версию Minecraft и загрузи" not in versions or "Выбрать версию" not in versions:
    raise SystemExit("New versions page title or choose-version button is missing.")
write(versions_rel, versions)

# 3. Simplify the Minecraft catalog: generated instance names, no manual name field.
ci_rel = JAVA + "/ui/screens/CreateInstanceScreen.kt"
ci = read(ci_rel)
ci = ci.replace('    var instanceName by remember { mutableStateOf("") }\n', '')
ci = ci.replace('    val installedInstances by InstanceManager.instances.collectAsState()\n', '')
ci = ci.replace('    var showInstalledVersions by remember { mutableStateOf(false) }\n', '')

header_start = ci.find('        BLSectionHeader(\n            title = "НОВАЯ СБОРКА"')
header_end = ci.find('        // =========================================================================\n        // BARIS ATAS:', header_start)
if header_start >= 0 and header_end >= 0:
    ci = ci[:header_start] + '''        BLSectionHeader(
            title = "ВЕРСИИ MINECRAFT",
            subtitle = "Выбери версию Minecraft и загрузи"
        )
        Spacer(Modifier.height(8.dp))
''' + ci[header_end:]
elif 'title = "ВЕРСИИ MINECRAFT"' not in ci:
    raise SystemExit("Old CreateInstanceScreen header was not found.")

top_start = ci.find('        // =========================================================================\n        // BARIS ATAS:')
top_end = ci.find('        // =========================================================================\n        // ISI:', top_start)
if top_start < 0 or top_end < 0:
    raise SystemExit("CreateInstanceScreen top toolbar boundaries were not found.")
new_toolbar = '''        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(bottom = 10.dp),
            horizontalArrangement = Arrangement.spacedBy(9.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            CiNavPill(onBack = onNavigateBack)
            Column(
                modifier = Modifier.weight(1f),
                verticalArrangement = Arrangement.spacedBy(3.dp)
            ) {
                Text(
                    text = summaryTitle,
                    color = if (hasChoice) AmberUi.Text else AmberUi.TextDim,
                    fontSize = 14.sp,
                    fontWeight = FontWeight.Bold,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
                Text(
                    text = if (summarySub.isNotBlank()) summarySub else "Выбери загрузчик и версию",
                    color = AmberUi.TextDim,
                    fontSize = 10.sp,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
            }
            CiDownloadButton(enabled = canInstall) {
                val mc = selectedVersion
                val readPack = pack
                val packFile = packHolder.file
                if (isModpack) {
                    if (readPack != null && packFile != null && !packHolder.handedOff) {
                        packHolder.handedOff = true
                        onModpackImport(
                            Instance(
                                id = "inst_${UUID.randomUUID()}",
                                name = defaultName.ifBlank { "Minecraft ${readPack.minecraft} ${packLoaderLabel}" },
                                mcVersion = readPack.minecraft,
                                loader = readPack.loader,
                                loaderVersion = if (readPack.loader == "vanilla") "" else packLoaderVersion,
                                icon = if (readPack.loader == "fabric") "fabric" else "crafting_table",
                                isDownloaded = false
                            ),
                            packFile,
                            ModpackStaging.archiveName(packName, readPack.source)
                        )
                    }
                } else if (mc != null) {
                    onInstanceCreated(
                        Instance(
                            id = "inst_${UUID.randomUUID()}",
                            name = defaultName.ifBlank { "$mc ${loaderInfo.label}" },
                            mcVersion = mc,
                            loader = selectedLoader,
                            loaderVersion = if (noLoaderVersions) "" else loaderVersion,
                            icon = if (selectedLoader == "fabric") "fabric" else "crafting_table",
                            isDownloaded = isEngine
                        )
                    )
                }
            }
        }

'''
ci = ci[:top_start] + new_toolbar + ci[top_end:]

ci = ci.replace('text = "Buat Instance",', 'text = "Версии",')
ci = ci.replace('ALL("Semua")', 'ALL("Все")')
ci = ci.replace('placeholder = "Cari versi..."', 'placeholder = "Найти версию..."')
ci = ci.replace('text = if (item.releaseTime.isBlank()) loaderLabel else "Dirilis ${item.releaseTime.take(10)}",',
                'text = if (item.releaseTime.isBlank()) loaderLabel else "Релиз ${item.releaseTime.take(10)}",')

if "instanceName" in ci:
    raise SystemExit("Manual instance-name field/state remains in CreateInstanceScreen.")
if 'title = "НОВАЯ СБОРКА"' in ci or "showInstalledVersions" in ci:
    raise SystemExit("Old create-build title or installed-count dialog remains.")
if "Выбери версию Minecraft и загрузи" not in ci or "CiDownloadButton" not in ci:
    raise SystemExit("New Minecraft catalog header or download action is missing.")

if "import androidx.compose.material3.Button\n" not in ci:
    ci = ci.replace("import androidx.compose.material3.Icon\n",
                    "import androidx.compose.material3.Button\nimport androidx.compose.material3.ButtonDefaults\nimport androidx.compose.material3.Icon\n", 1)

button_helper = '''@Composable
private fun CiDownloadButton(
    enabled: Boolean,
    onClick: () -> Unit
) {
    Button(
        onClick = onClick,
        enabled = enabled,
        modifier = Modifier.height(39.dp),
        shape = RoundedCornerShape(12.dp),
        colors = ButtonDefaults.buttonColors(
            containerColor = Color.White,
            contentColor = Color(0xFF101317),
            disabledContainerColor = Color(0xFF343B44),
            disabledContentColor = Color(0xFF9AA4AF)
        ),
        contentPadding = PaddingValues(horizontal = 12.dp, vertical = 7.dp)
    ) {
        Icon(Icons.Outlined.Download, contentDescription = null, modifier = Modifier.size(15.dp))
        Spacer(Modifier.width(5.dp))
        Text("Загрузить", fontSize = 10.sp, fontWeight = FontWeight.ExtraBold, maxLines = 1)
    }
}

'''
marker = "// -------------------------------------------------------------------- bagian kecil"
if marker not in ci:
    raise SystemExit("CreateInstanceScreen helper insertion marker was not found.")
if "private fun CiDownloadButton(" not in ci:
    ci = ci.replace(marker, button_helper + marker, 1)

write(ci_rel, ci)

# 4. Correct two Kotlin type/scope errors in the new main screen so the APK can compile.
home_rel = JAVA + "/ui/screens/BLHomeScene.kt"
home = read(home_rel)
box_anchor = '    BoxWithConstraints(modifier.fillMaxSize().background(Color.Black)) {\n'
if "val viewportHeight = maxHeight" not in home:
    if box_anchor not in home:
        raise SystemExit("Home BoxWithConstraints anchor was not found.")
    home = home.replace(box_anchor, box_anchor + "        val viewportHeight = maxHeight\n", 1)
home = home.replace("(maxHeight * 0.34f)", "(viewportHeight * 0.34f)")
home = home.replace(".heightIn(max = maxHeight * 0.73f)", ".heightIn(max = viewportHeight * 0.73f)")
home = home.replace(
    'val h = maxHeight.value',
    'val h = viewportHeight.value'
)
old_bg = '''            modifier = Modifier
                .background(
                    if (primary) Color.White
                    else Brush.verticalGradient(
                        listOf(Color.White.copy(alpha = 0.17f), Color.White.copy(alpha = 0.045f))
                    )
                )'''
new_bg = '''            modifier = Modifier
                .background(
                    Brush.verticalGradient(
                        if (primary) listOf(Color.White, Color.White)
                        else listOf(Color.White.copy(alpha = 0.17f), Color.White.copy(alpha = 0.045f))
                    )
                )'''
if old_bg in home:
    home = home.replace(old_bg, new_bg, 1)
elif 'Brush.verticalGradient(\n                        if (primary)' not in home:
    raise SystemExit("Home glass button background type anchor was not found.")
write(home_rel, home)

# Compile-time and source-level assertions.
assert '"versions" -> BLVersionsPage(' in dashboard
assert "Выбери версию Minecraft и загрузи" in versions
assert "Выбрать версию" in versions
assert "СОЗДАТЬ НОВУЮ СБОРКУ" not in versions
assert "instanceName" not in ci
assert "val viewportHeight = maxHeight" in home
assert "if (primary) Color.White" not in home
print("BL-Client 0.9.9: Versions library, compact choose-version button, auto-named downloads and main-screen Kotlin fixes applied.")
