package com.bountygaming.bountylauncher

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.painter.BitmapPainter
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.launch

private object BountyPalette {
    val background = Color(0xFF080A0D)
    val panel = Color(0xFF14181E)
    val panelRaised = Color(0xFF1D232B)
    val border = Color(0xFF303844)
    val text = Color(0xFFF4F6F8)
    val muted = Color(0xFFA8B2BE)
    val dim = Color(0xFF778391)
    val white = Color(0xFFFFFFFF)
    val ink = Color(0xFF101419)
    val danger = Color(0xFFE56B6B)
}

@Composable
fun BountyLauncherApp(
    services: LauncherServices,
    homeBackground: ImageBitmap?
) {
    val scope = rememberCoroutineScope()
    var currentPage by remember { mutableStateOf(LauncherPage.HOME) }
    var profiles by remember { mutableStateOf<List<LauncherProfile>>(emptyList()) }
    var catalog by remember { mutableStateOf<List<MojangVersion>>(emptyList()) }
    var selectedProfileId by remember { mutableStateOf<String?>(null) }
    var selectedVersionId by remember { mutableStateOf<String?>(null) }
    var catalogLoaded by remember { mutableStateOf(false) }
    var catalogBusy by remember { mutableStateOf(false) }
    var catalogError by remember { mutableStateOf<String?>(null) }
    var profileBusy by remember { mutableStateOf(false) }
    var actionError by remember { mutableStateOf<String?>(null) }
    var showCreateProfile by remember { mutableStateOf(false) }
    var showRenameProfile by remember { mutableStateOf(false) }
    var compactMenuOpen by remember { mutableStateOf(false) }

    fun reloadProfiles() {
        scope.launch {
            profileBusy = true
            runCatching { services.loadProfiles() }
                .onSuccess { loaded ->
                    profiles = loaded.sortedByDescending { it.createdAt }
                    if (profiles.none { it.id == selectedProfileId }) {
                        selectedProfileId = profiles.firstOrNull()?.id
                    }
                }
                .onFailure { actionError = it.message ?: "Не удалось прочитать профили." }
            profileBusy = false
        }
    }

    fun refreshCatalog() {
        scope.launch {
            catalogBusy = true
            catalogError = null
            runCatching { services.fetchVersionCatalog() }
                .onSuccess { versions ->
                    catalog = versions
                    catalogLoaded = true
                    if (selectedVersionId == null) {
                        selectedVersionId = versions.firstOrNull { it.type == "release" }?.id
                            ?: versions.firstOrNull()?.id
                    }
                }
                .onFailure {
                    catalogError = it.message ?: "Не удалось загрузить каталог Minecraft."
                }
            catalogBusy = false
        }
    }

    LaunchedEffect(Unit) {
        reloadProfiles()
        refreshCatalog()
    }

    MaterialTheme(
        colorScheme = darkColorScheme(
            primary = BountyPalette.white,
            onPrimary = BountyPalette.ink,
            background = BountyPalette.background,
            onBackground = BountyPalette.text,
            surface = BountyPalette.panel,
            onSurface = BountyPalette.text,
            secondary = BountyPalette.muted,
            outline = BountyPalette.border,
            error = BountyPalette.danger
        )
    ) {
        BoxWithConstraints(
            modifier = Modifier.fillMaxSize().background(BountyPalette.background)
        ) {
            val widthClass = when {
                maxWidth >= 1180.dp -> 2 // Full desktop navigation
                maxWidth >= 880.dp -> 1 // Compact icon rail
                else -> 0 // Laptop-width compact navigation
            }
            val shortWindow = maxHeight < 680.dp

            Column(Modifier.fillMaxSize()) {
                TopBar(
                    page = currentPage,
                    compactNavigation = widthClass == 0,
                    onOpenMenu = { compactMenuOpen = true },
                    onOpenAccounts = { currentPage = LauncherPage.ACCOUNTS }
                )

                Row(Modifier.weight(1f).fillMaxWidth()) {
                    if (widthClass > 0) {
                        NavigationRail(
                            currentPage = currentPage,
                            expanded = widthClass == 2,
                            onNavigate = { currentPage = it }
                        )
                    }

                    Column(
                        Modifier.weight(1f).fillMaxHeight()
                    ) {
                        if (widthClass == 0) {
                            CompactNavigation(
                                currentPage = currentPage,
                                onOpenMenu = { compactMenuOpen = true }
                            )
                        }

                        when (currentPage) {
                            LauncherPage.HOME -> HomePage(
                                profiles = profiles,
                                selectedProfileId = selectedProfileId,
                                background = homeBackground,
                                shortWindow = shortWindow,
                                onSelectProfile = { selectedProfileId = it },
                                onOpenVersions = { currentPage = LauncherPage.VERSIONS },
                                onOpenAccounts = { currentPage = LauncherPage.ACCOUNTS }
                            )
                            LauncherPage.VERSIONS -> VersionsPage(
                                profiles = profiles,
                                catalog = catalog,
                                selectedProfileId = selectedProfileId,
                                selectedVersionId = selectedVersionId,
                                busy = catalogBusy || profileBusy,
                                loaded = catalogLoaded,
                                error = catalogError,
                                actionError = actionError,
                                onRefresh = ::refreshCatalog,
                                onSelectVersion = { selectedVersionId = it },
                                onSelectProfile = { selectedProfileId = it },
                                onCreateProfile = { showCreateProfile = true },
                                onRenameProfile = { showRenameProfile = true },
                                onDeleteProfile = { id ->
                                    scope.launch {
                                        profileBusy = true
                                        runCatching { services.deleteProfile(id) }
                                            .onSuccess { updated ->
                                                profiles = updated
                                                if (selectedProfileId == id) selectedProfileId = updated.firstOrNull()?.id
                                            }
                                            .onFailure { actionError = it.message ?: "Не удалось удалить профиль." }
                                        profileBusy = false
                                    }
                                },
                                onClearActionError = { actionError = null }
                            )
                            else -> PortStatusPage(page = currentPage)
                        }
                    }
                }
            }

            if (compactMenuOpen) {
                CompactNavigationDialog(
                    currentPage = currentPage,
                    onDismiss = { compactMenuOpen = false },
                    onNavigate = {
                        currentPage = it
                        compactMenuOpen = false
                    }
                )
            }

            if (showCreateProfile) {
                CreateProfileDialog(
                    versions = catalog,
                    initialVersion = selectedVersionId,
                    onDismiss = { showCreateProfile = false },
                    onCreate = { name, version ->
                        scope.launch {
                            profileBusy = true
                            runCatching { services.createProfile(name, version) }
                                .onSuccess { created ->
                                    profiles = services.loadProfiles().sortedByDescending { it.createdAt }
                                    selectedProfileId = created.id
                                    showCreateProfile = false
                                    currentPage = LauncherPage.HOME
                                    actionError = null
                                }
                                .onFailure { actionError = it.message ?: "Не удалось создать профиль." }
                            profileBusy = false
                        }
                    }
                )
            }

            if (showRenameProfile) {
                val selected = profiles.firstOrNull { it.id == selectedProfileId }
                if (selected != null) {
                    RenameProfileDialog(
                        profile = selected,
                        onDismiss = { showRenameProfile = false },
                        onRename = { newName ->
                            scope.launch {
                                profileBusy = true
                                runCatching { services.renameProfile(selected.id, newName) }
                                    .onSuccess {
                                        profiles = it
                                        showRenameProfile = false
                                        actionError = null
                                    }
                                    .onFailure { actionError = it.message ?: "Не удалось переименовать профиль." }
                                profileBusy = false
                            }
                        }
                    )
                } else {
                    showRenameProfile = false
                }
            }
        }
    }
}

@Composable
private fun TopBar(
    page: LauncherPage,
    compactNavigation: Boolean,
    onOpenMenu: () -> Unit,
    onOpenAccounts: () -> Unit
) {
    Row(
        Modifier.fillMaxWidth()
            .height(70.dp)
            .background(Color(0xFF0F1217))
            .border(width = 1.dp, color = BountyPalette.border.copy(alpha = 0.7f))
            .padding(horizontal = 22.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        if (compactNavigation) {
            Surface(
                modifier = Modifier.size(40.dp).clip(RoundedCornerShape(10.dp)).clickable(onClick = onOpenMenu),
                color = BountyPalette.panelRaised
            ) {
                Box(contentAlignment = Alignment.Center) {
                    Text("☰", color = BountyPalette.text, fontSize = 21.sp)
                }
            }
            Spacer(Modifier.width(12.dp))
        }

        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text("Bounty Launcher", color = BountyPalette.text, fontSize = 18.sp, fontWeight = FontWeight.Bold)
            Text(
                "MINECRAFT JAVA EDITION  •  WINDOWS",
                color = BountyPalette.dim,
                fontSize = 9.sp,
                letterSpacing = 1.2.sp
            )
        }

        TextButton(onClick = onOpenAccounts) {
            Text("АККАУНТЫ", color = BountyPalette.text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
        }
        Spacer(Modifier.width(12.dp))
        Surface(
            shape = RoundedCornerShape(8.dp),
            color = BountyPalette.panelRaised,
            border = BorderStroke(1.dp, BountyPalette.border)
        ) {
            Text(
                "1.0.53 WINDOWS",
                color = BountyPalette.muted,
                fontSize = 10.sp,
                fontWeight = FontWeight.Bold,
                modifier = Modifier.padding(horizontal = 11.dp, vertical = 8.dp)
            )
        }
    }
}

@Composable
private fun NavigationRail(
    currentPage: LauncherPage,
    expanded: Boolean,
    onNavigate: (LauncherPage) -> Unit
) {
    Column(
        Modifier.width(if (expanded) 224.dp else 76.dp)
            .fillMaxHeight()
            .background(Color(0xFF0D1014))
            .border(width = 1.dp, color = BountyPalette.border.copy(alpha = 0.45f))
            .verticalScroll(rememberScrollState())
            .padding(horizontal = if (expanded) 13.dp else 8.dp, vertical = 16.dp),
        verticalArrangement = Arrangement.spacedBy(5.dp)
    ) {
        if (expanded) {
            Text(
                "РАЗДЕЛЫ",
                color = BountyPalette.dim,
                fontSize = 10.sp,
                fontWeight = FontWeight.Bold,
                letterSpacing = 1.15.sp,
                modifier = Modifier.padding(start = 10.dp, bottom = 9.dp)
            )
        }

        LauncherPage.entries.forEach { item ->
            val selected = item == currentPage
            val label = when (item) {
                LauncherPage.HOME -> "Главная"
                LauncherPage.VERSIONS -> "Версии"
                LauncherPage.CONTROLS -> "Управление"
                LauncherPage.STRETCH -> "Растяг"
                LauncherPage.FPS -> "FPS"
                LauncherPage.FEATURES -> "BL-Features"
                LauncherPage.MODS -> "Моды и текстурпаки"
                LauncherPage.ACCOUNTS -> "Аккаунты"
                LauncherPage.CROSSHAIR -> "Прицел"
                LauncherPage.SETTINGS -> "Настройки"
                LauncherPage.ABOUT -> "О клиенте"
            }
            Row(
                Modifier.fillMaxWidth()
                    .clip(RoundedCornerShape(9.dp))
                    .background(if (selected) BountyPalette.panelRaised else Color.Transparent)
                    .border(
                        width = if (selected) 1.dp else 0.dp,
                        color = if (selected) BountyPalette.border else Color.Transparent,
                        shape = RoundedCornerShape(9.dp)
                    )
                    .clickable { onNavigate(item) }
                    .padding(horizontal = if (expanded) 12.dp else 5.dp, vertical = 11.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = if (expanded) Arrangement.Start else Arrangement.Center
            ) {
                Box(
                    Modifier.size(26.dp).clip(RoundedCornerShape(7.dp))
                        .background(if (selected) BountyPalette.white else BountyPalette.panel),
                    contentAlignment = Alignment.Center
                ) {
                    Text(
                        item.title.take(1),
                        color = if (selected) BountyPalette.ink else BountyPalette.muted,
                        fontSize = 11.sp,
                        fontWeight = FontWeight.Bold
                    )
                }
                if (expanded) {
                    Spacer(Modifier.width(11.dp))
                    Text(
                        label,
                        color = if (selected) BountyPalette.text else BountyPalette.muted,
                        fontSize = 12.sp,
                        fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                }
            }
        }

        if (expanded) {
            Spacer(Modifier.height(8.dp))
            Text(
                "BOUNTY GAMING",
                color = BountyPalette.dim,
                fontSize = 9.sp,
                letterSpacing = 1.sp,
                modifier = Modifier.padding(start = 10.dp, top = 7.dp)
            )
        }
    }
}

@Composable
private fun CompactNavigation(
    currentPage: LauncherPage,
    onOpenMenu: () -> Unit
) {
    Row(
        Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Column(Modifier.weight(1f)) {
            Text(currentPage.title, color = BountyPalette.text, fontSize = 21.sp, fontWeight = FontWeight.Bold)
            Text(currentPage.subtitle, color = BountyPalette.muted, fontSize = 11.sp)
        }
        OutlinedButton(onClick = onOpenMenu, contentPadding = PaddingValues(horizontal = 14.dp, vertical = 8.dp)) {
            Text("РАЗДЕЛЫ", fontSize = 10.sp, fontWeight = FontWeight.Bold)
        }
    }
}

@Composable
private fun CompactNavigationDialog(
    currentPage: LauncherPage,
    onDismiss: () -> Unit,
    onNavigate: (LauncherPage) -> Unit
) {
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Разделы Bounty Launcher") },
        text = {
            Column(Modifier.heightIn(max = 520.dp).verticalScroll(rememberScrollState())) {
                LauncherPage.entries.forEach { page ->
                    TextButton(
                        onClick = { onNavigate(page) },
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Text(
                            if (page == currentPage) "✓  ${page.title}" else page.title,
                            color = if (page == currentPage) BountyPalette.text else BountyPalette.muted,
                            modifier = Modifier.fillMaxWidth()
                        )
                    }
                }
            }
        },
        confirmButton = {
            TextButton(onClick = onDismiss) { Text("Закрыть") }
        },
        containerColor = BountyPalette.panel
    )
}

@Composable
private fun HomePage(
    profiles: List<LauncherProfile>,
    selectedProfileId: String?,
    background: ImageBitmap?,
    shortWindow: Boolean,
    onSelectProfile: (String) -> Unit,
    onOpenVersions: () -> Unit,
    onOpenAccounts: () -> Unit
) {
    BoxWithConstraints(Modifier.fillMaxSize()) {
        val compact = maxWidth < 980.dp
        val bodyPadding = if (compact) 18.dp else 28.dp
        Box(Modifier.fillMaxSize().background(BountyPalette.background)) {
            if (background != null) {
                Image(
                    painter = BitmapPainter(background),
                    contentDescription = "Фон Bounty Launcher",
                    modifier = Modifier.fillMaxSize(),
                    contentScale = androidx.compose.ui.layout.ContentScale.Crop
                )
            }
            Box(
                Modifier.fillMaxSize().background(
                    Brush.horizontalGradient(
                        0f to Color.Black.copy(alpha = 0.54f),
                        0.52f to Color.Black.copy(alpha = 0.14f),
                        1f to Color.Black.copy(alpha = 0.42f)
                    )
                )
            )

            if (compact) {
                Column(
                    Modifier.fillMaxSize().verticalScroll(rememberScrollState())
                        .padding(bodyPadding),
                    verticalArrangement = Arrangement.spacedBy(16.dp)
                ) {
                    HomeHero(
                        profiles = profiles,
                        onOpenVersions = onOpenVersions,
                        onOpenAccounts = onOpenAccounts,
                        alignEnd = false
                    )
                    InstalledProfilesCard(
                        profiles = profiles,
                        selectedProfileId = selectedProfileId,
                        onSelectProfile = onSelectProfile,
                        modifier = Modifier.fillMaxWidth()
                    )
                }
            } else {
                Row(
                    Modifier.fillMaxSize().padding(bodyPadding),
                    horizontalArrangement = Arrangement.spacedBy(26.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(Modifier.weight(1.02f).fillMaxHeight(), verticalArrangement = Arrangement.Bottom) {
                        HomeHero(
                            profiles = profiles,
                            onOpenVersions = onOpenVersions,
                            onOpenAccounts = onOpenAccounts,
                            alignEnd = false
                        )
                    }
                    Column(
                        Modifier.weight(0.98f).fillMaxHeight(),
                        verticalArrangement = Arrangement.Top,
                        horizontalAlignment = Alignment.End
                    ) {
                        InstalledProfilesCard(
                            profiles = profiles,
                            selectedProfileId = selectedProfileId,
                            onSelectProfile = onSelectProfile,
                            modifier = Modifier.widthIn(max = 560.dp).fillMaxWidth()
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun HomeHero(
    profiles: List<LauncherProfile>,
    onOpenVersions: () -> Unit,
    onOpenAccounts: () -> Unit,
    alignEnd: Boolean
) {
    Column(
        horizontalAlignment = if (alignEnd) Alignment.End else Alignment.Start,
        verticalArrangement = Arrangement.spacedBy(13.dp)
    ) {
        Text(
            "Bounty Launcher",
            color = BountyPalette.text,
            fontSize = 32.sp,
            fontWeight = FontWeight.Black,
            letterSpacing = 0.2.sp
        )
        Text(
            "MINECRAFT JAVA EDITION",
            color = BountyPalette.muted,
            fontSize = 10.sp,
            letterSpacing = 1.4.sp
        )
        Row(horizontalArrangement = Arrangement.spacedBy(9.dp)) {
            Button(
                onClick = onOpenVersions,
                colors = ButtonDefaults.buttonColors(
                    containerColor = BountyPalette.white,
                    contentColor = BountyPalette.ink
                ),
                contentPadding = PaddingValues(horizontal = 24.dp, vertical = 13.dp)
            ) {
                Text("ВЕРСИИ И СБОРКИ", fontWeight = FontWeight.Bold, fontSize = 12.sp)
            }
            OutlinedButton(
                onClick = onOpenAccounts,
                border = BorderStroke(1.dp, BountyPalette.white.copy(alpha = 0.60f)),
                contentPadding = PaddingValues(horizontal = 18.dp, vertical = 13.dp)
            ) {
                Text("АККАУНТЫ", color = BountyPalette.text, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            }
        }
        if (profiles.isEmpty()) {
            Text(
                "Создай профиль Minecraft в разделе «Версии».",
                color = BountyPalette.text.copy(alpha = 0.82f),
                fontSize = 12.sp
            )
        }
    }
}

@Composable
private fun InstalledProfilesCard(
    profiles: List<LauncherProfile>,
    selectedProfileId: String?,
    onSelectProfile: (String) -> Unit,
    modifier: Modifier = Modifier
) {
    Surface(
        modifier,
        color = Color(0xE6161A20),
        shape = RoundedCornerShape(18.dp),
        border = BorderStroke(1.dp, Color.White.copy(alpha = 0.28f))
    ) {
        Column(
            Modifier.padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(9.dp)
        ) {
            Text(
                "СОХРАНЁННЫЕ ПРОФИЛИ",
                color = BountyPalette.text.copy(alpha = 0.88f),
                fontSize = 10.sp,
                fontWeight = FontWeight.Bold,
                letterSpacing = 1.sp
            )
            if (profiles.isEmpty()) {
                Text(
                    "Пока нет профилей. Открой «Версии и сборки», чтобы создать первый.",
                    color = BountyPalette.muted,
                    fontSize = 12.sp,
                    lineHeight = 17.sp,
                    modifier = Modifier.padding(vertical = 12.dp)
                )
            } else {
                profiles.take(6).forEach { profile ->
                    val selected = profile.id == selectedProfileId
                    Row(
                        Modifier.fillMaxWidth()
                            .clip(RoundedCornerShape(10.dp))
                            .background(if (selected) Color.White.copy(alpha = 0.15f) else Color.Black.copy(alpha = 0.14f))
                            .clickable { onSelectProfile(profile.id) }
                            .padding(horizontal = 10.dp, vertical = 9.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(9.dp)
                    ) {
                        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                            Text(
                                profile.name,
                                color = BountyPalette.text,
                                fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                                fontSize = 12.sp,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                            Text(
                                "Minecraft ${profile.versionId}  •  ${profile.loader.uppercase()}",
                                color = BountyPalette.muted,
                                fontSize = 10.sp,
                                maxLines = 1
                            )
                        }
                        if (selected) Text("✓", color = BountyPalette.text, fontWeight = FontWeight.Bold)
                    }
                }
            }
        }
    }
}

@Composable
private fun VersionsPage(
    profiles: List<LauncherProfile>,
    catalog: List<MojangVersion>,
    selectedProfileId: String?,
    selectedVersionId: String?,
    busy: Boolean,
    loaded: Boolean,
    error: String?,
    actionError: String?,
    onRefresh: () -> Unit,
    onSelectVersion: (String) -> Unit,
    onSelectProfile: (String) -> Unit,
    onCreateProfile: () -> Unit,
    onRenameProfile: () -> Unit,
    onDeleteProfile: (String) -> Unit,
    onClearActionError: () -> Unit
) {
    var category by remember { mutableStateOf(VersionCategory.RELEASE) }
    var search by remember { mutableStateOf("") }
    val filtered = remember(catalog, category, search) {
        catalog.filter { version ->
            (category == VersionCategory.ALL || version.category == category) &&
                version.id.contains(search.trim(), ignoreCase = true)
        }
    }

    BoxWithConstraints(Modifier.fillMaxSize()) {
        val stacked = maxWidth < 1040.dp
        val contentPadding = if (maxWidth < 820.dp) 15.dp else 25.dp
        Column(
            Modifier.fillMaxSize().verticalScroll(rememberScrollState())
                .padding(contentPadding),
            verticalArrangement = Arrangement.spacedBy(15.dp)
        ) {
            Row(
                Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Column(Modifier.weight(1f)) {
                    Text("Версии Minecraft", color = BountyPalette.text, fontSize = 25.sp, fontWeight = FontWeight.Bold)
                    Text(
                        "Официальный каталог Mojang и отдельные профили игры",
                        color = BountyPalette.muted,
                        fontSize = 12.sp
                    )
                }
                OutlinedButton(onClick = onRefresh, enabled = !busy) {
                    Text("ОБНОВИТЬ")
                }
            }

            if (actionError != null) {
                ErrorBanner(actionError, onClearActionError)
            }
            if (error != null) {
                ErrorBanner(error, onRefresh)
            }

            if (stacked) {
                CatalogPanel(
                    catalog = filtered,
                    busy = busy,
                    loaded = loaded,
                    category = category,
                    search = search,
                    selectedVersionId = selectedVersionId,
                    onCategory = { category = it },
                    onSearch = { search = it },
                    onSelectVersion = onSelectVersion,
                    modifier = Modifier.fillMaxWidth()
                )
                ProfilesPanel(
                    profiles = profiles,
                    selectedProfileId = selectedProfileId,
                    busy = busy,
                    onSelectProfile = onSelectProfile,
                    onCreate = onCreateProfile,
                    onRename = onRenameProfile,
                    onDelete = onDeleteProfile,
                    modifier = Modifier.fillMaxWidth()
                )
            } else {
                Row(
                    Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(16.dp)
                ) {
                    CatalogPanel(
                        catalog = filtered,
                        busy = busy,
                        loaded = loaded,
                        category = category,
                        search = search,
                        selectedVersionId = selectedVersionId,
                        onCategory = { category = it },
                        onSearch = { search = it },
                        onSelectVersion = onSelectVersion,
                        modifier = Modifier.weight(1.08f)
                    )
                    ProfilesPanel(
                        profiles = profiles,
                        selectedProfileId = selectedProfileId,
                        busy = busy,
                        onSelectProfile = onSelectProfile,
                        onCreate = onCreateProfile,
                        onRename = onRenameProfile,
                        onDelete = onDeleteProfile,
                        modifier = Modifier.weight(0.92f)
                    )
                }
            }
        }
    }
}

@Composable
private fun CatalogPanel(
    catalog: List<MojangVersion>,
    busy: Boolean,
    loaded: Boolean,
    category: VersionCategory,
    search: String,
    selectedVersionId: String?,
    onCategory: (VersionCategory) -> Unit,
    onSearch: (String) -> Unit,
    onSelectVersion: (String) -> Unit,
    modifier: Modifier = Modifier
) {
    Surface(
        modifier,
        color = BountyPalette.panel,
        shape = RoundedCornerShape(17.dp),
        border = BorderStroke(1.dp, BountyPalette.border)
    ) {
        Column(Modifier.padding(15.dp), verticalArrangement = Arrangement.spacedBy(11.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("КАТАЛОГ MINECRAFT", color = BountyPalette.text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                Spacer(Modifier.weight(1f))
                if (busy) CircularProgressIndicator(Modifier.size(17.dp), strokeWidth = 2.dp, color = BountyPalette.text)
            }
            OutlinedTextField(
                value = search,
                onValueChange = onSearch,
                modifier = Modifier.fillMaxWidth(),
                singleLine = true,
                label = { Text("Поиск версии") }
            )
            Row(
                Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(6.dp)
            ) {
                VersionCategory.entries.forEach { item ->
                    val selected = item == category
                    if (selected) {
                        Button(
                            onClick = { onCategory(item) },
                            contentPadding = PaddingValues(horizontal = 11.dp, vertical = 6.dp),
                            colors = ButtonDefaults.buttonColors(
                                containerColor = BountyPalette.white,
                                contentColor = BountyPalette.ink
                            )
                        ) { Text(item.title, fontSize = 10.sp) }
                    } else {
                        OutlinedButton(
                            onClick = { onCategory(item) },
                            contentPadding = PaddingValues(horizontal = 11.dp, vertical = 6.dp)
                        ) { Text(item.title, fontSize = 10.sp, color = BountyPalette.muted) }
                    }
                }
            }
            if (!loaded && !busy) {
                Text("Каталог ещё не загружен.", color = BountyPalette.muted, fontSize = 12.sp)
            } else if (catalog.isEmpty() && !busy) {
                Text("По этим условиям версии не найдены.", color = BountyPalette.muted, fontSize = 12.sp)
            } else {
                Column(
                    Modifier.fillMaxWidth().heightIn(min = 180.dp, max = 470.dp).verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(4.dp)
                ) {
                    catalog.take(250).forEach { version ->
                        val selected = version.id == selectedVersionId
                        Row(
                            Modifier.fillMaxWidth()
                                .clip(RoundedCornerShape(8.dp))
                                .background(if (selected) BountyPalette.panelRaised else Color.Transparent)
                                .clickable { onSelectVersion(version.id) }
                                .padding(horizontal = 10.dp, vertical = 9.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                                Text(version.id, color = BountyPalette.text, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                                Text(version.category.title, color = BountyPalette.dim, fontSize = 10.sp)
                            }
                            if (selected) Text("ВЫБРАНА", color = BountyPalette.text, fontSize = 9.sp, fontWeight = FontWeight.Bold)
                        }
                    }
                }
            }
            Text(
                "${catalog.size} версий в выбранной категории",
                color = BountyPalette.dim,
                fontSize = 10.sp
            )
        }
    }
}

@Composable
private fun ProfilesPanel(
    profiles: List<LauncherProfile>,
    selectedProfileId: String?,
    busy: Boolean,
    onSelectProfile: (String) -> Unit,
    onCreate: () -> Unit,
    onRename: () -> Unit,
    onDelete: (String) -> Unit,
    modifier: Modifier = Modifier
) {
    Surface(
        modifier,
        color = BountyPalette.panel,
        shape = RoundedCornerShape(17.dp),
        border = BorderStroke(1.dp, BountyPalette.border)
    ) {
        Column(Modifier.padding(15.dp), verticalArrangement = Arrangement.spacedBy(11.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("ПРОФИЛИ СБОРОК", color = BountyPalette.text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                Spacer(Modifier.weight(1f))
                Text("${profiles.size}", color = BountyPalette.dim, fontSize = 11.sp)
            }
            if (profiles.isEmpty()) {
                Text(
                    "Профилей пока нет. Выбери версию в каталоге и создай отдельный профиль.",
                    color = BountyPalette.muted,
                    fontSize = 12.sp,
                    lineHeight = 18.sp,
                    modifier = Modifier.padding(vertical = 16.dp)
                )
            } else {
                Column(
                    Modifier.fillMaxWidth().heightIn(min = 120.dp, max = 340.dp).verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(5.dp)
                ) {
                    profiles.forEach { profile ->
                        val selected = profile.id == selectedProfileId
                        Row(
                            Modifier.fillMaxWidth().clip(RoundedCornerShape(9.dp))
                                .background(if (selected) BountyPalette.panelRaised else Color.Transparent)
                                .clickable { onSelectProfile(profile.id) }
                                .padding(10.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(8.dp)
                        ) {
                            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                                Text(profile.name, color = BountyPalette.text, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                                Text("Minecraft ${profile.versionId} · ${profile.loader.uppercase()}", color = BountyPalette.dim, fontSize = 10.sp)
                            }
                            if (selected) Text("✓", color = BountyPalette.text)
                        }
                    }
                }
                Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                    OutlinedButton(onClick = onRename, enabled = selectedProfileId != null && !busy) {
                        Text("ПЕРЕИМЕНОВАТЬ", fontSize = 9.sp)
                    }
                    OutlinedButton(onClick = { selectedProfileId?.let(onDelete) }, enabled = selectedProfileId != null && !busy) {
                        Text("УДАЛИТЬ", fontSize = 9.sp)
                    }
                }
            }
            Button(
                onClick = onCreate,
                enabled = !busy,
                modifier = Modifier.fillMaxWidth(),
                colors = ButtonDefaults.buttonColors(
                    containerColor = BountyPalette.white,
                    contentColor = BountyPalette.ink
                )
            ) {
                Text("СОЗДАТЬ ПРОФИЛЬ", fontWeight = FontWeight.Bold, fontSize = 11.sp)
            }
            Text(
                "Сейчас сохраняются профили и каталог версий. Установка игры и запуск Windows Java runtime подключаются отдельным backend-этапом.",
                color = BountyPalette.dim,
                fontSize = 10.sp,
                lineHeight = 15.sp
            )
        }
    }
}

@Composable
private fun ErrorBanner(message: String, onAction: () -> Unit) {
    Surface(
        color = Color(0xFF321D20),
        shape = RoundedCornerShape(10.dp),
        border = BorderStroke(1.dp, BountyPalette.danger.copy(alpha = 0.4f))
    ) {
        Row(
            Modifier.fillMaxWidth().padding(11.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            Text(message, color = Color(0xFFFFC5C5), fontSize = 11.sp, modifier = Modifier.weight(1f))
            TextButton(onClick = onAction) { Text("ПОВТОРИТЬ", color = Color.White, fontSize = 9.sp) }
        }
    }
}

@Composable
private fun PortStatusPage(page: LauncherPage) {
    val description = when (page) {
        LauncherPage.CONTROLS -> "В Windows будут перенесены реальные настройки клавиатуры, мыши и игровых сочетаний. Экранные сенсорные элементы Android в ПК-клиент не копируются."
        LauncherPage.STRETCH -> "Переносится работа с окном Minecraft, соотношением сторон и GPU scaling для поддерживаемых драйверов."
        LauncherPage.FPS -> "Здесь будут параметры Minecraft Java Edition, записываемые в options.txt выбранного профиля."
        LauncherPage.FEATURES -> "Перенос ограничен разрешёнными индикаторами Keyboard HUD, Mouse HUD и CPU HUD, а также Photo Mode и статистикой."
        LauncherPage.MODS -> "Этот раздел будет показывать совместимость и информацию. Загрузка сторонних модов и дополнительных файлов не включается."
        LauncherPage.ACCOUNTS -> "Переносится авторизация Microsoft и управление офлайн-профилями для Minecraft Java Edition."
        LauncherPage.CROSSHAIR -> "Содержимое Android-раздела будет адаптировано к мыши и экрану ПК. Дополнительные HUD не включаются."
        LauncherPage.SETTINGS -> "Системные пути, память, обновления, масштаб интерфейса и поведение окон Windows."
        LauncherPage.ABOUT -> "Bounty Launcher — Windows desktop порт Android BL-Client 1.0.53."
        else -> page.subtitle
    }

    BoxWithConstraints(Modifier.fillMaxSize().padding(24.dp)) {
        Column(
            Modifier.widthIn(max = 860.dp).fillMaxWidth()
                .clip(RoundedCornerShape(18.dp))
                .background(BountyPalette.panel)
                .border(1.dp, BountyPalette.border, RoundedCornerShape(18.dp))
                .padding(24.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Text(page.title, color = BountyPalette.text, fontSize = 24.sp, fontWeight = FontWeight.Bold)
            Text(description, color = BountyPalette.muted, fontSize = 13.sp, lineHeight = 20.sp)
            Text(
                "Раздел пока не активирован. Здесь не показываются фиктивные переключатели или кнопки.",
                color = BountyPalette.dim,
                fontSize = 11.sp
            )
        }
    }
}

@Composable
private fun CreateProfileDialog(
    versions: List<MojangVersion>,
    initialVersion: String?,
    onDismiss: () -> Unit,
    onCreate: (String, String) -> Unit
) {
    var name by remember { mutableStateOf("") }
    var selectedVersion by remember { mutableStateOf(initialVersion ?: versions.firstOrNull()?.id.orEmpty()) }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Новый профиль Minecraft") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedTextField(
                    value = name,
                    onValueChange = { name = it },
                    singleLine = true,
                    label = { Text("Название профиля") }
                )
                Text("Версия: $selectedVersion", color = BountyPalette.muted, fontSize = 12.sp)
                Column(Modifier.heightIn(max = 220.dp).verticalScroll(rememberScrollState())) {
                    versions.take(100).forEach { version ->
                        TextButton(
                            onClick = { selectedVersion = version.id },
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Text(
                                if (selectedVersion == version.id) "✓  ${version.id}" else version.id,
                                color = if (selectedVersion == version.id) BountyPalette.text else BountyPalette.muted,
                                modifier = Modifier.fillMaxWidth()
                            )
                        }
                    }
                }
            }
        },
        confirmButton = {
            TextButton(onClick = { onCreate(name, selectedVersion) }, enabled = name.trim().length in 2..32 && selectedVersion.isNotBlank()) {
                Text("СОЗДАТЬ")
            }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("ОТМЕНА") } },
        containerColor = BountyPalette.panel
    )
}

@Composable
private fun RenameProfileDialog(
    profile: LauncherProfile,
    onDismiss: () -> Unit,
    onRename: (String) -> Unit
) {
    var name by remember(profile.id) { mutableStateOf(profile.name) }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Переименовать профиль") },
        text = {
            OutlinedTextField(
                value = name,
                onValueChange = { name = it },
                singleLine = true,
                label = { Text("Новое название") }
            )
        },
        confirmButton = {
            TextButton(onClick = { onRename(name) }, enabled = name.trim().length in 2..32) {
                Text("СОХРАНИТЬ")
            }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("ОТМЕНА") } },
        containerColor = BountyPalette.panel
    )
}
