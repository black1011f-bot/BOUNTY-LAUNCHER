package com.bountygaming.bountylauncher

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.EnterTransition
import androidx.compose.animation.ExitTransition
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.togetherWith
import androidx.compose.animation.core.tween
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
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Slider
import androidx.compose.material3.Switch
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.compositionLocalOf
import androidx.compose.runtime.collectAsState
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
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.launch

internal object BountyPalette {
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

internal val LocalUiAnimations = compositionLocalOf { true }
internal val LocalCardOutlines = compositionLocalOf { true }
internal val LocalPanelOpacityPercent = compositionLocalOf { 100 }
internal val LocalBackgroundDimPercent = compositionLocalOf { 0 }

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
    var installedProfileIds by remember { mutableStateOf<Set<String>>(emptySet()) }
    var activeOperationProfileId by remember { mutableStateOf<String?>(null) }
    var operationProgress by remember { mutableStateOf(0f) }
    var operationMessage by remember { mutableStateOf("") }
    var playerName by remember { mutableStateOf("Player") }
    var accounts by remember { mutableStateOf<List<LauncherAccount>>(emptyList()) }
    var selectedAccountId by remember { mutableStateOf<String?>(null) }
    var microsoftChallenge by remember { mutableStateOf<MicrosoftLoginChallenge?>(null) }
    var microsoftLoginBusy by remember { mutableStateOf(false) }
    var microsoftLoginStatus by remember { mutableStateOf("") }
    var lastLaunchMessage by remember { mutableStateOf<String?>(null) }
    var graphicsSettings by remember { mutableStateOf(LauncherGraphicsSettings()) }
    var graphicsBusy by remember { mutableStateOf(false) }
    var graphicsMessage by remember { mutableStateOf("") }
    var soundSettings by remember { mutableStateOf(LauncherSoundSettings()) }
    var soundBusy by remember { mutableStateOf(false) }
    var soundMessage by remember { mutableStateOf("") }
    var overlaySettings by remember { mutableStateOf(LauncherOverlaySettings()) }
    var sessionStats by remember { mutableStateOf(LauncherSessionStats()) }
    var desktopSettings by remember { mutableStateOf(LauncherDesktopSettings()) }
    var showWelcomeGuide by remember { mutableStateOf(false) }
    var welcomeGuideStep by remember { mutableStateOf(0) }
    var storagePaths by remember { mutableStateOf<LauncherStoragePaths?>(null) }
    var keyBindings by remember { mutableStateOf<List<LauncherKeyBinding>>(emptyList()) }
    var controlsStatus by remember { mutableStateOf("") }
    var foldersStatus by remember { mutableStateOf("") }
    var desktopSettingsStatus by remember { mutableStateOf("") }
    var storageBusy by remember { mutableStateOf(false) }
    val overlaySnapshot by services.overlaySnapshot().collectAsState()

    fun refreshSessionStats() {
        scope.launch {
            runCatching { services.loadSessionStats() }
                .onSuccess { sessionStats = it }
        }
    }

    fun loadDesktopSettings() {
        scope.launch {
            runCatching { services.loadDesktopSettings() }
                .onSuccess {
                    desktopSettings = it
                    if (!it.onboardingCompleted) showWelcomeGuide = true
                }
                .onFailure { desktopSettingsStatus = it.message ?: "Не удалось загрузить параметры Windows." }
        }
    }

    fun finishWelcomeGuide() {
        showWelcomeGuide = false
        welcomeGuideStep = 0
        val updated = desktopSettings.copy(onboardingCompleted = true)
        desktopSettings = updated
        scope.launch { runCatching { services.saveDesktopSettings(updated) } }
    }

    fun replayWelcomeGuide() {
        welcomeGuideStep = 0
        showWelcomeGuide = true
    }

    fun saveDesktopSettings() {
        scope.launch {
            storageBusy = true
            val requestedRamMb = desktopSettings.maximumRamMb
            runCatching { services.saveDesktopSettings(desktopSettings) }
                .onSuccess {
                    val persisted = services.loadDesktopSettings()
                    desktopSettings = persisted
                    desktopSettingsStatus = if (persisted.maximumRamMb < requestedRamMb) {
                        "Выделение RAM ограничено до ${persisted.maximumRamMb} MB с учётом памяти этого ПК."
                    } else {
                        "Настройки сохранены. Память и режим окна применятся при следующем запуске Minecraft."
                    }
                }
                .onFailure { desktopSettingsStatus = it.message ?: "Не удалось сохранить параметры Windows." }
            storageBusy = false
        }
    }

    fun refreshStoragePaths() {
        scope.launch {
            runCatching { services.loadStoragePaths() }
                .onSuccess { storagePaths = it }
                .onFailure { desktopSettingsStatus = it.message ?: "Не удалось прочитать папки приложения." }
        }
    }

    fun chooseStorageDirectory() {
        if (overlaySnapshot.running || storageBusy) return
        val previousRoot = storagePaths?.root
        scope.launch {
            storageBusy = true
            runCatching { services.chooseStorageDirectory() }
                .onSuccess {
                    storagePaths = it
                    profiles = services.loadProfiles().sortedByDescending { profile -> profile.createdAt }
                    installedProfileIds = profiles.filter { profile ->
                        runCatching { services.isProfileInstalled(profile.id, profile.versionId) }.getOrDefault(false)
                    }.map { it.id }.toSet()
                    desktopSettingsStatus = if (it.root == previousRoot) {
                        "Папка хранения не изменена."
                    } else {
                        "Папка хранения изменена. Исходная папка оставлена как резервная копия."
                    }
                }
                .onFailure { desktopSettingsStatus = it.message ?: "Не удалось сменить папку хранения." }
            storageBusy = false
        }
    }

    fun openDirectory(path: String) {
        scope.launch {
            runCatching { services.openDirectory(path) }
                .onFailure { desktopSettingsStatus = it.message ?: "Не удалось открыть папку." }
        }
    }

    fun importDefaultMinecraftData() {
        val profileId = selectedProfileId
        if (profileId.isNullOrBlank()) {
            foldersStatus = "Сначала выбери профиль Minecraft."
            return
        }
        scope.launch {
            storageBusy = true
            runCatching { services.importExistingMinecraftData(profileId) }
                .onSuccess { foldersStatus = it }
                .onFailure { foldersStatus = it.message ?: "Не удалось импортировать игровые данные." }
            storageBusy = false
        }
    }

    fun refreshKeyBindings() {
        scope.launch {
            runCatching { services.loadKeyBindings(selectedProfileId) }
                .onSuccess {
                    keyBindings = it
                    controlsStatus = if (selectedProfileId == null) "Выбери профиль Minecraft."
                        else "Настройки клавиш загружены."
                }
                .onFailure { controlsStatus = it.message ?: "Не удалось прочитать клавиши." }
        }
    }

    fun saveKeyBindings() {
        if (selectedProfileId == null) {
            controlsStatus = "Сначала выбери профиль Minecraft."
            return
        }
        scope.launch {
            storageBusy = true
            runCatching { services.saveKeyBindings(selectedProfileId, keyBindings) }
                .onSuccess { controlsStatus = "Клавиши сохранены в options.txt выбранного профиля." }
                .onFailure { controlsStatus = it.message ?: "Не удалось сохранить клавиши." }
            storageBusy = false
        }
    }

    fun resetKeyBindings() {
        keyBindings = listOf(
            LauncherKeyBinding("key_key.forward", "Движение вперёд", "W"),
            LauncherKeyBinding("key_key.left", "Движение влево", "A"),
            LauncherKeyBinding("key_key.back", "Движение назад", "S"),
            LauncherKeyBinding("key_key.right", "Движение вправо", "D"),
            LauncherKeyBinding("key_key.jump", "Прыжок", "Space"),
            LauncherKeyBinding("key_key.sneak", "Присесть", "Shift"),
            LauncherKeyBinding("key_key.sprint", "Бег", "Ctrl"),
            LauncherKeyBinding("key_key.inventory", "Инвентарь", "E"),
            LauncherKeyBinding("key_key.drop", "Выбросить предмет", "Q"),
            LauncherKeyBinding("key_key.chat", "Чат", "T"),
            LauncherKeyBinding("key_key.playerlist", "Список игроков", "Tab"),
            LauncherKeyBinding("key_key.attack", "Атака", "Mouse1"),
            LauncherKeyBinding("key_key.use", "Использовать предмет", "Mouse2")
        )
        controlsStatus = "Стандартные клавиши восстановлены в редакторе. Нажми «Сохранить клавиши»."
    }

    fun reloadProfiles() {
        scope.launch {
            profileBusy = true
            runCatching { services.loadProfiles() }
                .onSuccess { loaded ->
                    profiles = loaded.sortedByDescending { it.createdAt }
                    if (profiles.none { it.id == selectedProfileId }) {
                        selectedProfileId = profiles.firstOrNull()?.id
                    }
                    installedProfileIds = loaded.filter { profile ->
                        runCatching { services.isProfileInstalled(profile.id, profile.versionId) }.getOrDefault(false)
                    }.map { it.id }.toSet()
                }
                .onFailure { actionError = it.message ?: "Не удалось прочитать профили." }
            profileBusy = false
        }
    }

    fun installProfile(profile: LauncherProfile) {
        if (activeOperationProfileId != null) return
        scope.launch {
            activeOperationProfileId = profile.id
            operationProgress = 0f
            operationMessage = "Подготовка установки…"
            lastLaunchMessage = null
            runCatching {
                services.installProfile(profile.id, profile.versionId) { fraction, message ->
                    operationProgress = fraction
                    operationMessage = message
                }
            }.onSuccess {
                installedProfileIds = installedProfileIds + profile.id
                actionError = null
                operationMessage = "Minecraft ${profile.versionId} установлен."
            }.onFailure {
                actionError = it.message ?: "Не удалось установить Minecraft."
            }
            activeOperationProfileId = null
        }
    }

    fun launchProfile(profile: LauncherProfile) {
        if (activeOperationProfileId != null) return
        scope.launch {
            activeOperationProfileId = profile.id
            operationProgress = 0f
            operationMessage = "Подготавливаем Minecraft…"
            lastLaunchMessage = null
            runCatching {
                services.launchProfile(profile.id, profile.versionId, playerName) { fraction, message ->
                    operationProgress = fraction
                    operationMessage = message
                }
            }.onSuccess {
                lastLaunchMessage = it
                installedProfileIds = installedProfileIds + profile.id
                actionError = null
            }.onFailure {
                actionError = it.message ?: "Не удалось запустить Minecraft."
            }
            activeOperationProfileId = null
        }
    }

    fun loadOverlaySettings() {
        scope.launch {
            runCatching { services.loadOverlaySettings() }
                .onSuccess { overlaySettings = it }
                .onFailure { actionError = it.message ?: "Не удалось загрузить HUD настройки." }
        }
    }

    fun saveOverlaySettings(settings: LauncherOverlaySettings) {
        overlaySettings = settings
        scope.launch {
            runCatching { services.saveOverlaySettings(settings) }
                .onFailure { actionError = it.message ?: "Не удалось сохранить HUD настройки." }
        }
    }

    fun togglePhotoMode() {
        scope.launch {
            runCatching { services.togglePhotoMode() }
                .onSuccess { overlaySettings = services.loadOverlaySettings() }
                .onFailure { actionError = it.message ?: "Не удалось переключить Photo Mode." }
        }
    }

    fun loadSoundSettings() {
        scope.launch {
            soundBusy = true
            runCatching { services.loadSoundSettings() }
                .onSuccess {
                    soundSettings = it
                    soundMessage = "Уровни звука загружены."
                }
                .onFailure { actionError = it.message ?: "Не удалось загрузить звук." }
            soundBusy = false
        }
    }

    fun saveSoundSettings(settings: LauncherSoundSettings) {
        soundSettings = settings
        scope.launch {
            soundBusy = true
            runCatching { services.saveSoundSettings(settings, selectedProfileId) }
                .onSuccess {
                    soundMessage = if (selectedProfileId == null) "Уровни сохранены для следующих профилей."
                    else "Уровни звука записаны в профиль Minecraft."
                }
                .onFailure { actionError = it.message ?: "Не удалось сохранить уровни звука." }
            soundBusy = false
        }
    }

    fun loadGraphicsSettings() {
        scope.launch {
            graphicsBusy = true
            runCatching {
                val profileSettings = selectedProfileId?.let { services.readGraphicsFromProfile(it) }
                profileSettings ?: services.loadGraphicsSettings()
            }.onSuccess {
                graphicsSettings = it
                graphicsMessage = "Настройки загружены."
            }.onFailure {
                actionError = it.message ?: "Не удалось загрузить графику."
            }
            graphicsBusy = false
        }
    }

    fun saveGraphicsSettings(settings: LauncherGraphicsSettings) {
        graphicsSettings = settings
        scope.launch {
            graphicsBusy = true
            runCatching { services.saveGraphicsSettings(settings, selectedProfileId) }
                .onSuccess { graphicsMessage = if (selectedProfileId == null) "Настройки сохранены для следующих профилей." else "Настройки записаны в профиль Minecraft." }
                .onFailure { actionError = it.message ?: "Не удалось сохранить графические настройки." }
            graphicsBusy = false
        }
    }

    fun applyGraphicsPreset(preset: String) {
        scope.launch {
            graphicsBusy = true
            runCatching {
                services.applyGraphicsPreset(preset, selectedProfileId)
                services.loadGraphicsSettings()
            }.onSuccess {
                graphicsSettings = it
                graphicsMessage = "Профиль «$preset» применён."
                actionError = null
            }.onFailure { actionError = it.message ?: "Не удалось применить графический профиль." }
            graphicsBusy = false
        }
    }

    fun reloadAccounts() {
        scope.launch {
            runCatching { services.loadAccounts() }
                .onSuccess { accounts = it }
                .onFailure { actionError = it.message ?: "Не удалось загрузить аккаунты." }
            selectedAccountId = runCatching { services.loadSelectedAccountId() }.getOrNull()
        }
    }

    fun createOfflineAccount() {
        if (!playerName.trim().matches(Regex("[A-Za-z0-9_]{3,16}"))) {
            actionError = "Офлайн-ник должен содержать 3–16 латинских букв, цифр или подчёркиваний."
            return
        }
        scope.launch {
            runCatching {
                services.saveOfflinePlayerName(playerName)
                services.createOfflineAccount(playerName)
            }.onSuccess {
                accounts = it
                selectedAccountId = it.firstOrNull()?.id
                actionError = null
            }.onFailure { actionError = it.message ?: "Не удалось создать офлайн-профиль." }
        }
    }

    fun selectAccount(id: String) {
        scope.launch {
            runCatching { services.selectAccount(id) }
                .onSuccess {
                    accounts = it
                    selectedAccountId = id
                    actionError = null
                }
                .onFailure { actionError = it.message ?: "Не удалось выбрать аккаунт." }
        }
    }

    fun deleteAccount(id: String) {
        scope.launch {
            runCatching { services.deleteAccount(id) }
                .onSuccess {
                    accounts = it
                    selectedAccountId = it.firstOrNull { account -> account.selected }?.id
                    actionError = null
                }
                .onFailure { actionError = it.message ?: "Не удалось удалить аккаунт." }
        }
    }

    fun beginMicrosoftLogin() {
        if (microsoftLoginBusy) return
        scope.launch {
            microsoftLoginBusy = true
            microsoftLoginStatus = "Запрашиваем код Microsoft…"
            microsoftChallenge = null
            runCatching { services.startMicrosoftLogin() }
                .onSuccess {
                    microsoftChallenge = it
                    microsoftLoginStatus = "Код получен. Открой страницу Microsoft и подтверди вход."
                    actionError = null
                }
                .onFailure {
                    microsoftLoginStatus = ""
                    actionError = it.message ?: "Не удалось начать вход Microsoft."
                }
            microsoftLoginBusy = false
        }
    }

    fun completeMicrosoftLogin() {
        val challenge = microsoftChallenge ?: return
        if (microsoftLoginBusy) return
        scope.launch {
            microsoftLoginBusy = true
            microsoftLoginStatus = "Открываем страницу Microsoft…"
            runCatching {
                services.openMicrosoftVerificationPage(challenge.verificationUri)
                services.completeMicrosoftLogin(challenge) { microsoftLoginStatus = it }
            }.onSuccess {
                accounts = it
                selectedAccountId = it.firstOrNull { account -> account.selected }?.id
                microsoftChallenge = null
                microsoftLoginStatus = "Аккаунт Microsoft добавлен."
                actionError = null
            }.onFailure {
                actionError = it.message ?: "Не удалось завершить вход Microsoft."
            }
            microsoftLoginBusy = false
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
        reloadAccounts()
        refreshCatalog()
        loadGraphicsSettings()
        loadSoundSettings()
        loadOverlaySettings()
        refreshSessionStats()
        loadDesktopSettings()
        refreshStoragePaths()
        runCatching { services.loadOfflinePlayerName() }
            .onSuccess { playerName = it }
    }
    LaunchedEffect(selectedProfileId, currentPage) {
        if (currentPage == LauncherPage.FPS) loadGraphicsSettings()
        if (currentPage == LauncherPage.CONTROLS) refreshKeyBindings()
    }

    LaunchedEffect(overlaySnapshot.running) {
        if (!overlaySnapshot.running) refreshSessionStats()
    }

    val systemDensity = LocalDensity.current
    val scaledDensity = Density(
        density = systemDensity.density * (desktopSettings.uiScalePercent.coerceIn(80, 130) / 100f),
        fontScale = systemDensity.fontScale
    )
    CompositionLocalProvider(
        LocalDensity provides scaledDensity,
        LocalUiAnimations provides desktopSettings.uiAnimations,
        LocalCardOutlines provides desktopSettings.outlineOn,
        LocalPanelOpacityPercent provides desktopSettings.panelOpacityPercent,
        LocalBackgroundDimPercent provides desktopSettings.backgroundDimPercent
    ) {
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
            val layout = ResponsivePolicy.resolve(maxWidth.value.toInt(), maxHeight.value.toInt())
            val navigationCollapsed = layout.navigation == NavigationMode.COLLAPSED

            Column(Modifier.fillMaxSize()) {
                TopBar(
                    page = currentPage,
                    compactNavigation = navigationCollapsed,
                    onOpenMenu = { compactMenuOpen = true },
                    onOpenAccounts = { currentPage = LauncherPage.ACCOUNTS }
                )

                Row(Modifier.weight(1f).fillMaxWidth()) {
                    if (!navigationCollapsed) {
                        NavigationRail(
                            currentPage = currentPage,
                            expanded = layout.navigation == NavigationMode.EXPANDED,
                            onNavigate = { currentPage = it }
                        )
                    }

                    Column(
                        Modifier.weight(1f).fillMaxHeight()
                    ) {
                        if (navigationCollapsed) {
                            CompactNavigation(
                                currentPage = currentPage,
                                onOpenMenu = { compactMenuOpen = true }
                            )
                        }

                        val animationsEnabled = LocalUiAnimations.current
                        AnimatedContent(
                            targetState = currentPage,
                            transitionSpec = {
                                if (animationsEnabled) {
                                    fadeIn(tween(190)) + slideInHorizontally { it / 24 } togetherWith fadeOut(tween(140))
                                } else {
                                    EnterTransition.None togetherWith ExitTransition.None
                                }
                            },
                            label = "bounty-launcher-page"
                        ) { activePage ->
                        when (activePage) {
                            LauncherPage.HOME -> HomePage(
                                profiles = profiles,
                                selectedProfileId = selectedProfileId,
                                background = homeBackground,
                                shortWindow = layout.compactSpacing,
                                stackedContent = layout.stackedContent,
                                onSelectProfile = { selectedProfileId = it },
                                onOpenVersions = { currentPage = LauncherPage.VERSIONS },
                                onOpenAccounts = { currentPage = LauncherPage.ACCOUNTS }
                            )
                            LauncherPage.FPS -> FpsPage(
                                settings = graphicsSettings,
                                busy = graphicsBusy,
                                status = graphicsMessage,
                                onChange = { graphicsSettings = it },
                                onCommit = ::saveGraphicsSettings,
                                onPreset = ::applyGraphicsPreset
                            )
                            LauncherPage.SETTINGS -> SettingsPage(
                                settings = soundSettings,
                                busy = soundBusy,
                                status = soundMessage,
                                desktopSettings = desktopSettings,
                                storagePaths = storagePaths,
                                desktopStatus = desktopSettingsStatus,
                                desktopBusy = storageBusy || overlaySnapshot.running,
                                onDesktopSettingsChange = { desktopSettings = it },
                                onSaveDesktopSettings = ::saveDesktopSettings,
                                onChooseStorage = ::chooseStorageDirectory,
                                onOpenDirectory = ::openDirectory,
                                onChange = { soundSettings = it },
                                onCommit = ::saveSoundSettings
                            )
                            LauncherPage.FEATURES -> FeaturesPage(
                                settings = overlaySettings,
                                snapshot = overlaySnapshot,
                                sessionStats = sessionStats,
                                onChange = ::saveOverlaySettings,
                                onPhotoMode = ::togglePhotoMode
                            )
                            LauncherPage.VERSIONS -> VersionsPage(
                                profiles = profiles,
                                catalog = catalog,
                                selectedProfileId = selectedProfileId,
                                selectedVersionId = selectedVersionId,
                                installedProfileIds = installedProfileIds,
                                activeOperationProfileId = activeOperationProfileId,
                                operationProgress = operationProgress,
                                operationMessage = operationMessage,
                                busy = catalogBusy || profileBusy || activeOperationProfileId != null,
                                loaded = catalogLoaded,
                                error = catalogError,
                                actionError = actionError,
                                lastLaunchMessage = lastLaunchMessage,
                                onRefresh = ::refreshCatalog,
                                onSelectVersion = { selectedVersionId = it },
                                onSelectProfile = { selectedProfileId = it },
                                onCreateProfile = { showCreateProfile = true },
                                onRenameProfile = { showRenameProfile = true },
                                onInstallProfile = ::installProfile,
                                onLaunchProfile = ::launchProfile,
                                onDeleteProfile = { id ->
                                    scope.launch {
                                        profileBusy = true
                                        runCatching { services.deleteProfile(id) }
                                            .onSuccess { updated ->
                                                profiles = updated
                                                installedProfileIds = installedProfileIds - id
                                                if (selectedProfileId == id) selectedProfileId = updated.firstOrNull()?.id
                                            }
                                            .onFailure { actionError = it.message ?: "Не удалось удалить профиль." }
                                        profileBusy = false
                                    }
                                },
                                onClearActionError = { actionError = null }
                            )
                            LauncherPage.ACCOUNTS -> AccountsPage(
                                accounts = accounts,
                                selectedAccountId = selectedAccountId,
                                playerName = playerName,
                                microsoftChallenge = microsoftChallenge,
                                microsoftLoginBusy = microsoftLoginBusy,
                                microsoftLoginStatus = microsoftLoginStatus,
                                onPlayerNameChange = { playerName = it },
                                onCreateOfflineAccount = ::createOfflineAccount,
                                onBeginMicrosoftLogin = ::beginMicrosoftLogin,
                                onCompleteMicrosoftLogin = ::completeMicrosoftLogin,
                                onSelectAccount = ::selectAccount,
                                onDeleteAccount = ::deleteAccount,
                                actionError = actionError
                            )
                            LauncherPage.CONTROLS -> DesktopControlsPage(
                                bindings = keyBindings,
                                profileName = profiles.firstOrNull { it.id == selectedProfileId }?.name,
                                enabled = !storageBusy && !overlaySnapshot.running && selectedProfileId != null,
                                status = controlsStatus,
                                onBindingChange = { changed -> keyBindings = keyBindings.map { if (it.id == changed.id) changed else it } },
                                onSave = ::saveKeyBindings,
                                onReset = ::resetKeyBindings
                            )
                            LauncherPage.STRETCH -> DesktopStretchPage(
                                settings = desktopSettings,
                                enabled = !storageBusy && !overlaySnapshot.running,
                                status = desktopSettingsStatus,
                                onChange = { desktopSettings = it },
                                onSave = ::saveDesktopSettings
                            )
                            LauncherPage.MODS -> DesktopProfileFoldersPage(
                                profileId = selectedProfileId,
                                storage = storagePaths,
                                status = foldersStatus,
                                busy = storageBusy || overlaySnapshot.running,
                                onOpen = ::openDirectory,
                                onImportDefault = { importDefaultMinecraftData() }
                            )
                            LauncherPage.CROSSHAIR -> DesktopCrosshairPage()
                            LauncherPage.ABOUT -> DesktopAboutPage(
                                storage = storagePaths,
                                onOpenDirectory = ::openDirectory,
                                onReplayGuide = ::replayWelcomeGuide
                            )
                            else -> PortStatusPage(page = activePage)
                        }
                        }
                        if (showWelcomeGuide) {
                            DesktopWelcomeGuide(
                                step = welcomeGuideStep,
                                onStepChange = { welcomeGuideStep = it },
                                onFinish = ::finishWelcomeGuide,
                                onSkip = ::finishWelcomeGuide
                            )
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
    stackedContent: Boolean,
    onSelectProfile: (String) -> Unit,
    onOpenVersions: () -> Unit,
    onOpenAccounts: () -> Unit
) {
    BoxWithConstraints(Modifier.fillMaxSize()) {
        val compact = stackedContent || maxWidth < 1040.dp
        val bodyPadding = if (shortWindow) 12.dp else if (compact) 18.dp else 28.dp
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
                        0f to Color.Black.copy(alpha = (0.54f + LocalBackgroundDimPercent.current.coerceIn(0, 90) / 170f).coerceAtMost(0.94f)),
                        0.52f to Color.Black.copy(alpha = (0.14f + LocalBackgroundDimPercent.current.coerceIn(0, 90) / 180f).coerceAtMost(0.82f)),
                        1f to Color.Black.copy(alpha = (0.42f + LocalBackgroundDimPercent.current.coerceIn(0, 90) / 170f).coerceAtMost(0.94f))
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
    installedProfileIds: Set<String>,
    activeOperationProfileId: String?,
    operationProgress: Float,
    operationMessage: String,
    busy: Boolean,
    loaded: Boolean,
    error: String?,
    actionError: String?,
    lastLaunchMessage: String?,
    onRefresh: () -> Unit,
    onSelectVersion: (String) -> Unit,
    onSelectProfile: (String) -> Unit,
    onCreateProfile: () -> Unit,
    onRenameProfile: () -> Unit,
    onInstallProfile: (LauncherProfile) -> Unit,
    onLaunchProfile: (LauncherProfile) -> Unit,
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
            if (lastLaunchMessage != null) {
                Surface(
                    color = BountyPalette.panelRaised,
                    shape = RoundedCornerShape(10.dp),
                    border = BorderStroke(1.dp, BountyPalette.border)
                ) {
                    Text(lastLaunchMessage, color = BountyPalette.text, fontSize = 11.sp,
                        modifier = Modifier.fillMaxWidth().padding(11.dp))
                }
            }
            if (activeOperationProfileId != null) {
                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text(operationMessage, color = BountyPalette.muted, fontSize = 11.sp)
                    LinearProgressIndicator(
                        progress = { operationProgress },
                        modifier = Modifier.fillMaxWidth(),
                        color = BountyPalette.white,
                        trackColor = BountyPalette.panelRaised
                    )
                }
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
                    installedProfileIds = installedProfileIds,
                    activeOperationProfileId = activeOperationProfileId,
                    busy = busy,
                    onSelectProfile = onSelectProfile,
                    onCreate = onCreateProfile,
                    onRename = onRenameProfile,
                    onInstall = onInstallProfile,
                    onLaunch = onLaunchProfile,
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
                        installedProfileIds = installedProfileIds,
                        activeOperationProfileId = activeOperationProfileId,
                        busy = busy,
                        onSelectProfile = onSelectProfile,
                        onCreate = onCreateProfile,
                        onRename = onRenameProfile,
                        onInstall = onInstallProfile,
                        onLaunch = onLaunchProfile,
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
    installedProfileIds: Set<String>,
    activeOperationProfileId: String?,
    busy: Boolean,
    onSelectProfile: (String) -> Unit,
    onCreate: () -> Unit,
    onRename: () -> Unit,
    onInstall: (LauncherProfile) -> Unit,
    onLaunch: (LauncherProfile) -> Unit,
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
                val selectedProfile = profiles.firstOrNull { it.id == selectedProfileId }
                if (selectedProfile != null) {
                    val runningOperation = activeOperationProfileId == selectedProfile.id
                    Button(
                        onClick = {
                            if (selectedProfile.id in installedProfileIds) onLaunch(selectedProfile)
                            else onInstall(selectedProfile)
                        },
                        enabled = !busy,
                        modifier = Modifier.fillMaxWidth(),
                        colors = ButtonDefaults.buttonColors(
                            containerColor = BountyPalette.white,
                            contentColor = BountyPalette.ink
                        )
                    ) {
                        Text(
                            when {
                                runningOperation -> "ВЫПОЛНЯЕТСЯ…"
                                selectedProfile.id in installedProfileIds -> "ИГРАТЬ"
                                else -> "УСТАНОВИТЬ MINECRAFT"
                            },
                            fontWeight = FontWeight.Bold,
                            fontSize = 11.sp
                        )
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
                "Установка использует официальный каталог Mojang, Windows x64 libraries и Java runtime. Дополнительные файлы и моды не загружаются.",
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
private fun FeaturesPage(
    settings: LauncherOverlaySettings,
    snapshot: LauncherOverlaySnapshot,
    sessionStats: LauncherSessionStats,
    onChange: (LauncherOverlaySettings) -> Unit,
    onPhotoMode: () -> Unit
) {
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(24.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        Text("BL-Features", color = BountyPalette.text, fontSize = 25.sp, fontWeight = FontWeight.Bold)
        Text("Три разрешённых индикатора и режим фотографии Minecraft", color = BountyPalette.muted, fontSize = 12.sp)

        SettingsCard("ИГРОВЫЕ ИНДИКАТОРЫ", @Composable {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                SettingsToggle("Keyboard HUD — WASD, Space, Shift, Ctrl", settings.showKeyboard, true) {
                    onChange(settings.copy(showKeyboard = it))
                }
                SettingsToggle("Mouse HUD — ЛКМ, СКМ, ПКМ и боковые кнопки", settings.showMouse, true) {
                    onChange(settings.copy(showMouse = it))
                }
                SettingsToggle("CPU HUD — загрузка процессора и RAM ПК", settings.showCpu, true) {
                    onChange(settings.copy(showCpu = it))
                }
            }
        })

        SettingsCard("PHOTO MODE", @Composable {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text(
                    "Photo Mode скрывает Bounty HUD и переключает штатный Minecraft HUD клавишей F1.",
                    color = BountyPalette.muted,
                    fontSize = 11.sp,
                    lineHeight = 17.sp
                )
                Button(
                    onClick = onPhotoMode,
                    colors = ButtonDefaults.buttonColors(
                        containerColor = BountyPalette.white,
                        contentColor = BountyPalette.ink
                    )
                ) {
                    Text(if (settings.photoMode) "ВЫЙТИ ИЗ PHOTO MODE" else "ВКЛЮЧИТЬ PHOTO MODE", fontSize = 10.sp, fontWeight = FontWeight.Bold)
                }
            }
        })

        SettingsCard("РАСПОЛОЖЕНИЕ И ВИД", @Composable {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                SettingsSlider(
                    "Масштаб HUD", settings.scalePercent.toFloat(), "${settings.scalePercent}%",
                    60f..160f, 19, true,
                    { onChange(settings.copy(scalePercent = it.toInt())) },
                    { onChange(settings.copy(scalePercent = settings.scalePercent)) }
                )
                SettingsSlider(
                    "Прозрачность HUD", settings.opacityPercent.toFloat(), "${settings.opacityPercent}%",
                    25f..100f, 14, true,
                    { onChange(settings.copy(opacityPercent = it.toInt())) },
                    { onChange(settings.copy(opacityPercent = settings.opacityPercent)) }
                )
                Text("Положение Keyboard HUD", color = BountyPalette.text, fontSize = 11.sp)
                SettingsSlider(
                    "По горизонтали", settings.keyboardXPercent.toFloat(), "${settings.keyboardXPercent}%",
                    0f..90f, 17, true,
                    { onChange(settings.copy(keyboardXPercent = it.toInt())) },
                    { onChange(settings.copy(keyboardXPercent = settings.keyboardXPercent)) }
                )
                SettingsSlider(
                    "По вертикали", settings.keyboardYPercent.toFloat(), "${settings.keyboardYPercent}%",
                    0f..90f, 17, true,
                    { onChange(settings.copy(keyboardYPercent = it.toInt())) },
                    { onChange(settings.copy(keyboardYPercent = settings.keyboardYPercent)) }
                )
                Text("Положение Mouse HUD", color = BountyPalette.text, fontSize = 11.sp)
                SettingsSlider(
                    "По горизонтали", settings.mouseXPercent.toFloat(), "${settings.mouseXPercent}%",
                    0f..90f, 17, true,
                    { onChange(settings.copy(mouseXPercent = it.toInt())) },
                    { onChange(settings.copy(mouseXPercent = settings.mouseXPercent)) }
                )
                SettingsSlider(
                    "По вертикали", settings.mouseYPercent.toFloat(), "${settings.mouseYPercent}%",
                    0f..90f, 17, true,
                    { onChange(settings.copy(mouseYPercent = it.toInt())) },
                    { onChange(settings.copy(mouseYPercent = settings.mouseYPercent)) }
                )
                Text("Положение CPU HUD", color = BountyPalette.text, fontSize = 11.sp)
                SettingsSlider(
                    "По горизонтали", settings.cpuXPercent.toFloat(), "${settings.cpuXPercent}%",
                    0f..90f, 17, true,
                    { onChange(settings.copy(cpuXPercent = it.toInt())) },
                    { onChange(settings.copy(cpuXPercent = settings.cpuXPercent)) }
                )
                SettingsSlider(
                    "По вертикали", settings.cpuYPercent.toFloat(), "${settings.cpuYPercent}%",
                    0f..90f, 17, true,
                    { onChange(settings.copy(cpuYPercent = it.toInt())) },
                    { onChange(settings.copy(cpuYPercent = settings.cpuYPercent)) }
                )
            }
        })

        SettingsCard("ИСТОРИЯ ИГРОВЫХ СЕССИЙ", @Composable {
            Column(verticalArrangement = Arrangement.spacedBy(5.dp)) {
                Text(
                    "Всего запусков: ${sessionStats.totalSessions}",
                    color = BountyPalette.text,
                    fontSize = 12.sp,
                    fontWeight = FontWeight.SemiBold
                )
                Text(
                    "Общее время в игре: ${formatSessionDuration(sessionStats.totalSeconds)}",
                    color = BountyPalette.muted,
                    fontSize = 11.sp
                )
                Text(
                    "Последняя сессия: ${formatSessionDuration(sessionStats.lastSessionSeconds)}",
                    color = BountyPalette.muted,
                    fontSize = 11.sp
                )
            }
        })

        SettingsCard("ТЕКУЩАЯ СЕССИЯ", @Composable {
            Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text(
                    if (snapshot.running) "Minecraft запущен · PID ${snapshot.gamePid}" else "Игра не запущена",
                    color = BountyPalette.text,
                    fontSize = 12.sp,
                    fontWeight = FontWeight.SemiBold
                )
                Text("CPU: ${snapshot.cpuPercent}% · RAM PC: ${snapshot.memoryMb?.let { "$it MB" } ?: "—"}", color = BountyPalette.muted, fontSize = 11.sp)
                Text(
                    "Время сессии: ${snapshot.sessionSeconds / 60} мин ${snapshot.sessionSeconds % 60} сек",
                    color = BountyPalette.muted,
                    fontSize = 11.sp
                )
                Text(
                    "Нажатые клавиши: ${snapshot.pressedKeys.sorted().joinToString(" ") .ifBlank { "—" }}",
                    color = BountyPalette.dim,
                    fontSize = 10.sp
                )
                Text(
                    "Кнопки мыши: ${snapshot.pressedMouse.sorted().joinToString(" ") .ifBlank { "—" }}",
                    color = BountyPalette.dim,
                    fontSize = 10.sp
                )
                Text(
                    "Считываются только состояния разрешённых игровых кнопок; текст ввода не записывается.",
                    color = BountyPalette.dim,
                    fontSize = 10.sp,
                    lineHeight = 15.sp
                )
            }
        })
    }
}

private fun formatSessionDuration(totalSeconds: Long): String {
    val safe = totalSeconds.coerceAtLeast(0)
    val days = safe / 86_400
    val hours = (safe % 86_400) / 3_600
    val minutes = (safe % 3_600) / 60
    return when {
        days > 0 -> "${days} дн. ${hours} ч. ${minutes} мин."
        hours > 0 -> "${hours} ч. ${minutes} мин."
        else -> "${minutes} мин."
    }
}

@Composable
private fun SettingsPage(
    settings: LauncherSoundSettings,
    busy: Boolean,
    status: String,
    desktopSettings: LauncherDesktopSettings,
    storagePaths: LauncherStoragePaths?,
    desktopStatus: String,
    desktopBusy: Boolean,
    onDesktopSettingsChange: (LauncherDesktopSettings) -> Unit,
    onSaveDesktopSettings: () -> Unit,
    onChooseStorage: () -> Unit,
    onOpenDirectory: (String) -> Unit,
    onChange: (LauncherSoundSettings) -> Unit,
    onCommit: (LauncherSoundSettings) -> Unit
) {
    BoxWithConstraints(Modifier.fillMaxSize()) {
        val compact = maxWidth < 1040.dp
        Column(
            Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(if (compact) 15.dp else 25.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("Настройки", color = BountyPalette.text, fontSize = 25.sp, fontWeight = FontWeight.Bold)
                Text("Общие параметры и микшер звука Minecraft", color = BountyPalette.muted, fontSize = 12.sp)
                if (status.isNotBlank()) Text(status, color = BountyPalette.dim, fontSize = 10.sp)
                if (desktopStatus.isNotBlank()) Text(desktopStatus, color = BountyPalette.dim, fontSize = 10.sp)
            }
            DesktopAppearanceCard(
                settings = desktopSettings,
                busy = desktopBusy,
                onChange = onDesktopSettingsChange,
                onSave = onSaveDesktopSettings
            )
            DesktopSettingsStorageCard(
                settings = desktopSettings,
                storage = storagePaths,
                busy = desktopBusy,
                onSettingsChange = onDesktopSettingsChange,
                onSaveSettings = onSaveDesktopSettings,
                onChooseStorage = onChooseStorage,
                onOpenDirectory = onOpenDirectory
            )
            SettingsCard("МИКШЕР ЗВУКА", @Composable {
                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    SettingsSlider("Общая громкость", settings.master.toFloat(), "${settings.master}%", 0f..100f, 19, !busy,
                        { onChange(settings.copy(master = it.toInt())) },
                        { onCommit(settings.copy(master = settings.master)) })
                    SettingsSlider("Музыка", settings.music.toFloat(), "${settings.music}%", 0f..100f, 19, !busy,
                        { onChange(settings.copy(music = it.toInt())) },
                        { onCommit(settings.copy(music = settings.music)) })
                    SettingsSlider("Погода", settings.weather.toFloat(), "${settings.weather}%", 0f..100f, 19, !busy,
                        { onChange(settings.copy(weather = it.toInt())) },
                        { onCommit(settings.copy(weather = settings.weather)) })
                    SettingsSlider("Блоки", settings.blocks.toFloat(), "${settings.blocks}%", 0f..100f, 19, !busy,
                        { onChange(settings.copy(blocks = it.toInt())) },
                        { onCommit(settings.copy(blocks = settings.blocks)) })
                    SettingsSlider("Враждебные сущности", settings.hostile.toFloat(), "${settings.hostile}%", 0f..100f, 19, !busy,
                        { onChange(settings.copy(hostile = it.toInt())) },
                        { onCommit(settings.copy(hostile = settings.hostile)) })
                    SettingsSlider("Нейтральные сущности", settings.neutral.toFloat(), "${settings.neutral}%", 0f..100f, 19, !busy,
                        { onChange(settings.copy(neutral = it.toInt())) },
                        { onCommit(settings.copy(neutral = settings.neutral)) })
                    SettingsSlider("Игроки", settings.players.toFloat(), "${settings.players}%", 0f..100f, 19, !busy,
                        { onChange(settings.copy(players = it.toInt())) },
                        { onCommit(settings.copy(players = settings.players)) })
                    SettingsSlider("Окружение", settings.ambient.toFloat(), "${settings.ambient}%", 0f..100f, 19, !busy,
                        { onChange(settings.copy(ambient = it.toInt())) },
                        { onCommit(settings.copy(ambient = settings.ambient)) })
                    SettingsSlider("Голос", settings.voice.toFloat(), "${settings.voice}%", 0f..100f, 19, !busy,
                        { onChange(settings.copy(voice = it.toInt())) },
                        { onCommit(settings.copy(voice = settings.voice)) })
                    SettingsSlider("Музыкальные пластинки", settings.records.toFloat(), "${settings.records}%", 0f..100f, 19, !busy,
                        { onChange(settings.copy(records = it.toInt())) },
                        { onCommit(settings.copy(records = settings.records)) })
                }
            })
            if (busy) CircularProgressIndicator(Modifier.size(18.dp), color = BountyPalette.white, strokeWidth = 2.dp)
            Text(
                "Уровни применяются к options.txt выбранного профиля. Остальные параметры Minecraft сохраняются без изменений.",
                color = BountyPalette.dim,
                fontSize = 10.sp,
                lineHeight = 15.sp
            )
        }
    }
}

@Composable
private fun FpsPage(
    settings: LauncherGraphicsSettings,
    busy: Boolean,
    status: String,
    onChange: (LauncherGraphicsSettings) -> Unit,
    onCommit: (LauncherGraphicsSettings) -> Unit,
    onPreset: (String) -> Unit
) {
    BoxWithConstraints(Modifier.fillMaxSize()) {
        val compact = maxWidth < 1040.dp
        Column(
            Modifier.fillMaxSize().verticalScroll(rememberScrollState())
                .padding(if (compact) 15.dp else 25.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("FPS", color = BountyPalette.text, fontSize = 25.sp, fontWeight = FontWeight.Bold)
                Text("Производительность и графика Minecraft Java Edition", color = BountyPalette.muted, fontSize = 12.sp)
                if (status.isNotBlank()) Text(status, color = BountyPalette.dim, fontSize = 10.sp)
            }
            Column(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp))
                    .background(BountyPalette.panel).border(1.dp, BountyPalette.border, RoundedCornerShape(16.dp))
                    .padding(15.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Text("ПРОФИЛЬ ПРОИЗВОДИТЕЛЬНОСТИ", color = BountyPalette.text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                Row(
                    Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(7.dp)
                ) {
                    listOf("auto" to "Авто", "performance" to "Макс. FPS", "balanced" to "Баланс", "quality" to "Качество").forEach { (id, label) ->
                        if (settings.preset == id) {
                            Button(
                                onClick = { onPreset(id) },
                                enabled = !busy,
                                contentPadding = PaddingValues(horizontal = 13.dp, vertical = 7.dp),
                                colors = ButtonDefaults.buttonColors(containerColor = BountyPalette.white, contentColor = BountyPalette.ink)
                            ) { Text(label, fontSize = 10.sp) }
                        } else {
                            OutlinedButton(
                                onClick = { onPreset(id) },
                                enabled = !busy,
                                contentPadding = PaddingValues(horizontal = 13.dp, vertical = 7.dp)
                            ) { Text(label, fontSize = 10.sp, color = BountyPalette.muted) }
                        }
                    }
                }
                Text(
                    "Авто подбирает безопасные значения по памяти системы. Максимальный FPS увеличивает нагрузку и нагрев.",
                    color = BountyPalette.dim, fontSize = 10.sp, lineHeight = 15.sp
                )
            }

            val first = @Composable {
                Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    SettingsSlider(
                        title = "Лимит FPS",
                        value = settings.fpsLimit.toFloat(),
                        display = "${settings.fpsLimit} FPS",
                        range = 30f..260f,
                        steps = 22,
                        enabled = !busy,
                        onValue = { onChange(settings.copy(fpsLimit = it.toInt().coerceIn(30, 260), preset = "custom")) },
                        onFinish = { onCommit(settings.copy(preset = "custom")) }
                    )
                    SettingsSlider(
                        title = "Дальность прорисовки",
                        value = settings.renderDistance.toFloat(),
                        display = "${settings.renderDistance} чанков",
                        range = 2f..32f,
                        steps = 29,
                        enabled = !busy,
                        onValue = { onChange(settings.copy(renderDistance = it.toInt().coerceIn(2, 32), preset = "custom")) },
                        onFinish = { onCommit(settings.copy(renderDistance = settings.renderDistance, preset = "custom")) }
                    )
                    SettingsSlider(
                        title = "Дистанция симуляции",
                        value = settings.simulationDistance.toFloat(),
                        display = "${settings.simulationDistance} чанков",
                        range = 5f..32f,
                        steps = 26,
                        enabled = !busy,
                        onValue = { onChange(settings.copy(simulationDistance = it.toInt().coerceIn(5, 32), preset = "custom")) },
                        onFinish = { onCommit(settings.copy(simulationDistance = settings.simulationDistance, preset = "custom")) }
                    )
                }
            }

            val second = @Composable {
                Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    SettingsChoice(
                        title = "Графика",
                        options = listOf("Быстрая" to "fast", "Детальная" to "fancy"),
                        selected = settings.graphicsPreset,
                        enabled = !busy
                    ) { onCommit(settings.copy(graphicsPreset = it, preset = "custom")) }
                    SettingsChoice(
                        title = "Облака",
                        options = listOf("Выкл." to "off", "Быстрые" to "fast", "Детальные" to "fancy"),
                        selected = settings.clouds,
                        enabled = !busy
                    ) { onCommit(settings.copy(clouds = it, preset = "custom")) }
                    SettingsChoice(
                        title = "Частицы",
                        options = listOf("Все" to "0", "Меньше" to "1", "Минимум" to "2"),
                        selected = settings.particles.toString(),
                        enabled = !busy
                    ) { onCommit(settings.copy(particles = it.toInt(), preset = "custom")) }
                    SettingsSlider(
                        title = "Уровни mipmap",
                        value = settings.mipmapLevels.toFloat(),
                        display = settings.mipmapLevels.toString(),
                        range = 0f..4f,
                        steps = 3,
                        enabled = !busy,
                        onValue = { onChange(settings.copy(mipmapLevels = it.toInt().coerceIn(0, 4), preset = "custom")) },
                        onFinish = { onCommit(settings.copy(preset = "custom")) }
                    )
                }
            }

            if (compact) {
                SettingsCard("ПАРАМЕТРЫ ДВИЖКА", first)
                SettingsCard("КАЧЕСТВО ИЗОБРАЖЕНИЯ", second)
            } else {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(14.dp)) {
                    SettingsCard("ПАРАМЕТРЫ ДВИЖКА", first, Modifier.weight(1f))
                    SettingsCard("КАЧЕСТВО ИЗОБРАЖЕНИЯ", second, Modifier.weight(1f))
                }
            }

            SettingsCard("ДОПОЛНИТЕЛЬНЫЕ ПАРАМЕТРЫ", @Composable {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    SettingsSlider(
                        title = "Дальность сущностей",
                        value = settings.entityDistancePercent.toFloat(),
                        display = "${settings.entityDistancePercent}%",
                        range = 50f..200f,
                        steps = 29,
                        enabled = !busy,
                        onValue = { onChange(settings.copy(entityDistancePercent = it.toInt().coerceIn(50, 200), preset = "custom")) },
                        onFinish = { onCommit(settings.copy(preset = "custom")) }
                    )
                    SettingsSlider(
                        title = "Смешивание биомов",
                        value = settings.biomeBlendRadius.toFloat(),
                        display = "${settings.biomeBlendRadius}",
                        range = 0f..7f,
                        steps = 6,
                        enabled = !busy,
                        onValue = { onChange(settings.copy(biomeBlendRadius = it.toInt().coerceIn(0, 7), preset = "custom")) },
                        onFinish = { onCommit(settings.copy(preset = "custom")) }
                    )
                    SettingsToggle("Плавное освещение", settings.smoothLighting, !busy) {
                        onCommit(settings.copy(smoothLighting = it, preset = "custom"))
                    }
                    SettingsToggle("Тени сущностей", settings.entityShadows, !busy) {
                        onCommit(settings.copy(entityShadows = it, preset = "custom"))
                    }
                    SettingsToggle("Вертикальная синхронизация", settings.vsync, !busy) {
                        onCommit(settings.copy(vsync = it, preset = "custom"))
                    }
                }
            })
            if (busy) {
                CircularProgressIndicator(Modifier.size(18.dp), color = BountyPalette.white, strokeWidth = 2.dp)
            }
        }
    }
}

@Composable
private fun SettingsCard(
    title: String,
    content: @Composable () -> Unit,
    modifier: Modifier = Modifier
) {
    Column(
        modifier.fillMaxWidth()
            .clip(RoundedCornerShape(16.dp))
            .background(BountyPalette.panel.copy(alpha = LocalPanelOpacityPercent.current.coerceIn(45, 100) / 100f))
            .then(if (LocalCardOutlines.current) Modifier.border(1.dp, BountyPalette.border, RoundedCornerShape(16.dp)) else Modifier)
            .padding(15.dp),
        verticalArrangement = Arrangement.spacedBy(11.dp)
    ) {
        Text(title, color = BountyPalette.text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
        content()
    }
}

@Composable
private fun SettingsSlider(
    title: String,
    value: Float,
    display: String,
    range: ClosedFloatingPointRange<Float>,
    steps: Int,
    enabled: Boolean,
    onValue: (Float) -> Unit,
    onFinish: () -> Unit
) {
    Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(title, color = BountyPalette.text, fontSize = 11.sp, modifier = Modifier.weight(1f))
            Text(display, color = BountyPalette.muted, fontSize = 10.sp, fontWeight = FontWeight.Bold)
        }
        Slider(
            value = value.coerceIn(range),
            onValueChange = onValue,
            onValueChangeFinished = onFinish,
            valueRange = range,
            steps = steps,
            enabled = enabled
        )
    }
}

@Composable
private fun SettingsChoice(
    title: String,
    options: List<Pair<String, String>>,
    selected: String,
    enabled: Boolean,
    onSelect: (String) -> Unit
) {
    Column(verticalArrangement = Arrangement.spacedBy(5.dp)) {
        Text(title, color = BountyPalette.text, fontSize = 11.sp)
        Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            options.forEach { (label, value) ->
                if (selected == value) {
                    Button(
                        onClick = { onSelect(value) },
                        enabled = enabled,
                        contentPadding = PaddingValues(horizontal = 10.dp, vertical = 5.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = BountyPalette.white, contentColor = BountyPalette.ink)
                    ) { Text(label, fontSize = 9.sp) }
                } else {
                    OutlinedButton(
                        onClick = { onSelect(value) },
                        enabled = enabled,
                        contentPadding = PaddingValues(horizontal = 10.dp, vertical = 5.dp)
                    ) { Text(label, fontSize = 9.sp, color = BountyPalette.muted) }
                }
            }
        }
    }
}

@Composable
private fun SettingsToggle(title: String, checked: Boolean, enabled: Boolean, onCheckedChange: (Boolean) -> Unit) {
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        Text(title, color = BountyPalette.text, fontSize = 11.sp, modifier = Modifier.weight(1f))
        Switch(checked = checked, onCheckedChange = onCheckedChange, enabled = enabled)
    }
}

@Composable
private fun AccountsPage(
    accounts: List<LauncherAccount>,
    selectedAccountId: String?,
    playerName: String,
    microsoftChallenge: MicrosoftLoginChallenge?,
    microsoftLoginBusy: Boolean,
    microsoftLoginStatus: String,
    onPlayerNameChange: (String) -> Unit,
    onCreateOfflineAccount: () -> Unit,
    onBeginMicrosoftLogin: () -> Unit,
    onCompleteMicrosoftLogin: () -> Unit,
    onSelectAccount: (String) -> Unit,
    onDeleteAccount: (String) -> Unit,
    actionError: String?
) {
    val valid = playerName.trim().matches(Regex("[A-Za-z0-9_]{3,16}"))
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(24.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        Text("Аккаунты", color = BountyPalette.text, fontSize = 25.sp, fontWeight = FontWeight.Bold)
        if (actionError != null) ErrorBanner(actionError) {}
        Surface(
            Modifier.widthIn(max = 850.dp).fillMaxWidth(),
            color = BountyPalette.panel,
            shape = RoundedCornerShape(18.dp),
            border = BorderStroke(1.dp, BountyPalette.border)
        ) {
            Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Text("СОХРАНЁННЫЕ ПРОФИЛИ", color = BountyPalette.text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                if (accounts.isEmpty()) {
                    Text("Пока нет аккаунтов. Создай офлайн-профиль или войди через Microsoft.", color = BountyPalette.muted, fontSize = 12.sp)
                } else {
                    accounts.forEach { account ->
                        Row(
                            Modifier.fillMaxWidth()
                                .clip(RoundedCornerShape(10.dp))
                                .background(if (account.id == selectedAccountId) BountyPalette.panelRaised else Color.Transparent)
                                .border(
                                    if (account.id == selectedAccountId) 1.dp else 0.dp,
                                    if (account.id == selectedAccountId) BountyPalette.border else Color.Transparent,
                                    RoundedCornerShape(10.dp)
                                )
                                .padding(horizontal = 10.dp, vertical = 9.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(9.dp)
                        ) {
                            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                                Text(account.username, color = BountyPalette.text, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                                val provider = if (account.accountType == "microsoft") {
                                    "MICROSOFT" + if (account.email.isNotBlank()) " · " + account.email else ""
                                } else "ОФЛАЙН-ПРОФИЛЬ"
                                Text(provider, color = BountyPalette.dim, fontSize = 10.sp)
                            }
                            if (account.id == selectedAccountId) {
                                Text("ВЫБРАН", color = BountyPalette.text, fontSize = 9.sp, fontWeight = FontWeight.Bold)
                            } else {
                                TextButton(onClick = { onSelectAccount(account.id) }) {
                                    Text("ВЫБРАТЬ", fontSize = 9.sp)
                                }
                            }
                            TextButton(onClick = { onDeleteAccount(account.id) }) {
                                Text("УДАЛИТЬ", fontSize = 9.sp, color = BountyPalette.muted)
                            }
                        }
                    }
                }
            }
        }

        Surface(
            Modifier.widthIn(max = 850.dp).fillMaxWidth(),
            color = BountyPalette.panel,
            shape = RoundedCornerShape(18.dp),
            border = BorderStroke(1.dp, BountyPalette.border)
        ) {
            Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Text("ОФЛАЙН-ПРОФИЛЬ", color = BountyPalette.text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                Text(
                    "Для одиночной игры и серверов, разрешающих offline-mode. Не даёт доступ к Realms или серверам, требующим лицензионную сессию.",
                    color = BountyPalette.muted,
                    fontSize = 12.sp,
                    lineHeight = 18.sp
                )
                OutlinedTextField(
                    value = playerName,
                    onValueChange = onPlayerNameChange,
                    singleLine = true,
                    label = { Text("Игровой ник") },
                    supportingText = { Text("3–16 символов: латинские буквы, цифры и _") },
                    modifier = Modifier.fillMaxWidth()
                )
                Button(
                    onClick = onCreateOfflineAccount,
                    enabled = valid,
                    colors = ButtonDefaults.buttonColors(
                        containerColor = BountyPalette.white,
                        contentColor = BountyPalette.ink
                    )
                ) {
                    Text("СОЗДАТЬ ОФЛАЙН-ПРОФИЛЬ", fontWeight = FontWeight.Bold, fontSize = 11.sp)
                }
            }
        }

        Surface(
            Modifier.widthIn(max = 850.dp).fillMaxWidth(),
            color = BountyPalette.panel,
            shape = RoundedCornerShape(18.dp),
            border = BorderStroke(1.dp, BountyPalette.border)
        ) {
            Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Text("MICROSOFT", color = BountyPalette.text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                Text(
                    "Вход использует официальный Device Code Flow Microsoft, затем проверяет Xbox Live, XSTS и право доступа к Minecraft: Java Edition.",
                    color = BountyPalette.muted,
                    fontSize = 12.sp,
                    lineHeight = 18.sp
                )
                Button(
                    onClick = onBeginMicrosoftLogin,
                    enabled = !microsoftLoginBusy && microsoftChallenge == null,
                    colors = ButtonDefaults.buttonColors(
                        containerColor = BountyPalette.white,
                        contentColor = BountyPalette.ink
                    )
                ) {
                    Text("ВОЙТИ ЧЕРЕЗ MICROSOFT", fontWeight = FontWeight.Bold, fontSize = 11.sp)
                }
                if (microsoftLoginStatus.isNotBlank()) {
                    Text(microsoftLoginStatus, color = BountyPalette.muted, fontSize = 11.sp)
                }
                if (microsoftChallenge != null) {
                    Text("Код подтверждения Microsoft", color = BountyPalette.muted, fontSize = 11.sp)
                    SelectionContainer {
                        Text(
                            microsoftChallenge.userCode,
                            color = BountyPalette.text,
                            fontSize = 25.sp,
                            fontWeight = FontWeight.ExtraBold,
                            letterSpacing = 2.sp
                        )
                    }
                    Text(
                        "Открой страницу подтверждения, введи этот код и заверши вход. После этого Bounty Launcher получит профиль Minecraft.",
                        color = BountyPalette.muted,
                        fontSize = 11.sp,
                        lineHeight = 17.sp
                    )
                    Button(
                        onClick = onCompleteMicrosoftLogin,
                        enabled = !microsoftLoginBusy,
                        colors = ButtonDefaults.buttonColors(
                            containerColor = BountyPalette.white,
                            contentColor = BountyPalette.ink
                        )
                    ) {
                        Text(
                            if (microsoftLoginBusy) "ОЖИДАЕМ ПОДТВЕРЖДЕНИЯ…" else "ОТКРЫТЬ MICROSOFT И ПРОВЕРИТЬ",
                            fontSize = 10.sp,
                            fontWeight = FontWeight.Bold
                        )
                    }
                }
                Text(
                    "Microsoft refresh tokens хранятся в зашифрованном Windows DPAPI-хранилище текущего пользователя.",
                    color = BountyPalette.dim,
                    fontSize = 10.sp,
                    lineHeight = 15.sp
                )
            }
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
