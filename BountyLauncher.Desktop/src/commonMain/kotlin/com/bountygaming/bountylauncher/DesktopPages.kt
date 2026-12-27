package com.bountygaming.bountylauncher

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.window.Dialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Slider
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
fun DesktopControlsPage(
    bindings: List<LauncherKeyBinding>,
    profileName: String?,
    enabled: Boolean,
    status: String,
    onBindingChange: (LauncherKeyBinding) -> Unit,
    onSave: () -> Unit,
    onReset: () -> Unit
) {
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(22.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        Text("Управление", color = BountyPalette.text, fontSize = 25.sp, fontWeight = FontWeight.Bold)
        Text(
            profileName?.let { "Клавиши сохраняются отдельно в options.txt профиля «$it»." }
                ?: "Сначала создай или выбери профиль Minecraft.",
            color = BountyPalette.muted,
            fontSize = 12.sp
        )
        Surface(
            Modifier.widthIn(max = 920.dp).fillMaxWidth(),
            color = BountyPalette.panel.copy(alpha = LocalPanelOpacityPercent.current / 100f),
            shape = RoundedCornerShape(16.dp),
            border = if (LocalCardOutlines.current) androidx.compose.foundation.BorderStroke(1.dp, BountyPalette.border) else null
        ) {
            Column(Modifier.padding(17.dp), verticalArrangement = Arrangement.spacedBy(11.dp)) {
                Text("КЛАВИАТУРА И МЫШЬ", color = BountyPalette.text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                Text(
                    "Изменения записываются в настройки выбранного профиля Minecraft. Укажи клавишу (например W, Space, Shift, F1) или кнопку мыши (Mouse1/Mouse2).",
                    color = BountyPalette.muted,
                    fontSize = 11.sp,
                    lineHeight = 17.sp
                )
                bindings.forEach { binding ->
                    Row(
                        Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        Text(binding.label, color = BountyPalette.text, fontSize = 11.sp, modifier = Modifier.weight(1f))
                        OutlinedTextField(
                            value = binding.key,
                            onValueChange = { onBindingChange(binding.copy(key = it)) },
                            enabled = enabled,
                            singleLine = true,
                            keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.None),
                            modifier = Modifier.widthIn(min = 150.dp, max = 230.dp),
                            textStyle = TextStyle(color = BountyPalette.text, fontSize = 11.sp)
                        )
                    }
                }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(
                        onClick = onSave,
                        enabled = enabled,
                        colors = ButtonDefaults.buttonColors(containerColor = BountyPalette.white, contentColor = BountyPalette.ink)
                    ) { Text("СОХРАНИТЬ КЛАВИШИ", fontSize = 10.sp, fontWeight = FontWeight.Bold) }
                    OutlinedButton(onClick = onReset, enabled = enabled) {
                        Text("ПО УМОЛЧАНИЮ", color = BountyPalette.muted, fontSize = 10.sp)
                    }
                }
                if (status.isNotBlank()) Text(status, color = BountyPalette.dim, fontSize = 10.sp)
            }
        }
    }
}

@Composable
fun DesktopStretchPage(
    settings: LauncherDesktopSettings,
    enabled: Boolean,
    status: String,
    onChange: (LauncherDesktopSettings) -> Unit,
    onSave: () -> Unit
) {
    val modes = listOf(
        "Окно по настройкам Minecraft" to "native",
        "Без рамки на рабочую область монитора" to "borderless",
        "Окно 16:9" to "16:9",
        "Окно 16:10" to "16:10",
        "Окно 4:3" to "4:3"
    )
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(22.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        Text("Растягивание и окно игры", color = BountyPalette.text, fontSize = 25.sp, fontWeight = FontWeight.Bold)
        Text(
            "Настройка применяется к окну Minecraft Java Edition после запуска. Для режима без рамки используется рабочая область монитора; исходные стиль и размер окна сохраняются для возврата.",
            color = BountyPalette.muted,
            fontSize = 12.sp,
            lineHeight = 18.sp
        )
        Surface(
            Modifier.widthIn(max = 900.dp).fillMaxWidth(),
            color = BountyPalette.panel.copy(alpha = LocalPanelOpacityPercent.current / 100f),
            shape = RoundedCornerShape(16.dp),
            border = androidx.compose.foundation.BorderStroke(1.dp, BountyPalette.border)
        ) {
            Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                Text("РЕЖИМ ОКНА", color = BountyPalette.text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                modes.forEach { (label, value) ->
                    if (settings.windowMode == value) {
                        Button(
                            onClick = { onChange(settings.copy(windowMode = value)) },
                            enabled = enabled,
                            modifier = Modifier.fillMaxWidth(),
                            contentPadding = PaddingValues(horizontal = 12.dp, vertical = 10.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = BountyPalette.white, contentColor = BountyPalette.ink)
                        ) { Text(label, fontSize = 11.sp) }
                    } else {
                        OutlinedButton(
                            onClick = { onChange(settings.copy(windowMode = value)) },
                            enabled = enabled,
                            modifier = Modifier.fillMaxWidth(),
                            contentPadding = PaddingValues(horizontal = 12.dp, vertical = 10.dp)
                        ) { Text(label, color = BountyPalette.muted, fontSize = 11.sp) }
                    }
                }
                Button(
                    onClick = onSave,
                    enabled = enabled,
                    colors = ButtonDefaults.buttonColors(containerColor = BountyPalette.white, contentColor = BountyPalette.ink)
                ) { Text("СОХРАНИТЬ РЕЖИМ", fontSize = 10.sp, fontWeight = FontWeight.Bold) }
                if (status.isNotBlank()) Text(status, color = BountyPalette.dim, fontSize = 10.sp)
                Text(
                    "Это управление размером и стилем окна Windows. Оно не подменяет аппаратное масштабирование видеодрайвера NVIDIA, AMD или Intel.",
                    color = BountyPalette.dim,
                    fontSize = 10.sp,
                    lineHeight = 15.sp
                )
            }
        }
    }
}

@Composable
fun DesktopProfileFoldersPage(
    profileId: String?,
    storage: LauncherStoragePaths?,
    status: String,
    busy: Boolean,
    onOpen: (String) -> Unit,
    onImportDefault: (String) -> Unit
) {
    val profileRoot = if (storage != null && !profileId.isNullOrBlank()) {
        "${storage.instances.trimEnd('/', '\\')}/${fileSafeSegment(profileId)}/minecraft"
    } else null
    val folders = if (profileRoot != null) {
        listOf(
            Triple("Папка игры профиля", profileRoot, "Файлы выбранной версии Minecraft."),
            Triple("Моды", "$profileRoot/mods", "Minecraft загружает моды только при наличии совместимого Fabric, Forge, NeoForge или Quilt."),
            Triple("Resource Packs", "$profileRoot/resourcepacks", "Наборы ресурсов для обычного Minecraft Java Edition."),
            Triple("Shaders", "$profileRoot/shaderpacks", "Шейдеры требуют совместимого Iris/OptiFine и графического загрузчика."),
            Triple("Миры и Datapacks", "$profileRoot/saves", "Миры находятся здесь; datapacks размещаются в saves/<мир>/datapacks."),
            Triple("Скриншоты", "$profileRoot/screenshots", "Снимки экрана Minecraft."),
            Triple("Логи", "$profileRoot/logs", "Журналы выбранного профиля."),
            Triple("Модпаки / профили", storage!!.instances, "Каждая сборка Bounty Launcher хранится в отдельной папке профиля.")
        )
    } else emptyList()

    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(22.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        Text("Файлы Minecraft", color = BountyPalette.text, fontSize = 25.sp, fontWeight = FontWeight.Bold)
        Text(
            "Папки принадлежат выбранному профилю и создаются при открытии, если их ещё нет. Миры, resource packs и datapacks поддерживаются самим Minecraft. Эта сборка пока устанавливает Vanilla: Fabric/Forge/NeoForge и импорт модпаков ещё не реализованы, поэтому моды и шейдеры здесь пока не запускаются.",
            color = BountyPalette.muted,
            fontSize = 12.sp,
            lineHeight = 18.sp
        )
        if (!profileId.isNullOrBlank()) {
            Button(
                onClick = { onImportDefault(profileId) },
                enabled = !busy,
                colors = ButtonDefaults.buttonColors(containerColor = BountyPalette.white, contentColor = BountyPalette.ink)
            ) {
                Text("ИМПОРТИРОВАТЬ ИЗ СТАНДАРТНОЙ ПАПКИ MINECRAFT", fontSize = 9.sp, fontWeight = FontWeight.Bold)
            }
        }
        if (status.isNotBlank()) {
            Text(status, color = BountyPalette.muted, fontSize = 10.sp, lineHeight = 15.sp)
        }
        if (profileRoot == null) {
            Surface(
                Modifier.fillMaxWidth(),
                color = BountyPalette.panel.copy(alpha = LocalPanelOpacityPercent.current / 100f),
                shape = RoundedCornerShape(14.dp),
                border = androidx.compose.foundation.BorderStroke(1.dp, BountyPalette.border)
            ) {
                Text(
                    "Выбери профиль в разделе «Версии», чтобы открыть его игровые папки.",
                    color = BountyPalette.muted,
                    modifier = Modifier.padding(18.dp),
                    fontSize = 12.sp
                )
            }
        } else {
            folders.forEach { (title, path, detail) ->
                Surface(
                    Modifier.fillMaxWidth(),
                    color = BountyPalette.panel.copy(alpha = LocalPanelOpacityPercent.current / 100f),
                    shape = RoundedCornerShape(14.dp),
                    border = androidx.compose.foundation.BorderStroke(1.dp, BountyPalette.border)
                ) {
                    Column(Modifier.padding(15.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        Text(title, color = BountyPalette.text, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                        Text(detail, color = BountyPalette.muted, fontSize = 10.sp)
                        Text(path, color = BountyPalette.dim, fontSize = 9.sp)
                        OutlinedButton(onClick = { onOpen(path) }) {
                            Text("ОТКРЫТЬ ПАПКУ", color = BountyPalette.text, fontSize = 9.sp)
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun DesktopCrosshairPage() {
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(22.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        Text("Прицел", color = BountyPalette.text, fontSize = 25.sp, fontWeight = FontWeight.Bold)
        Surface(
            Modifier.widthIn(max = 900.dp).fillMaxWidth(),
            color = BountyPalette.panel.copy(alpha = LocalPanelOpacityPercent.current / 100f),
            shape = RoundedCornerShape(16.dp),
            border = androidx.compose.foundation.BorderStroke(1.dp, BountyPalette.border)
        ) {
            Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                Text("СТАНДАРТНЫЙ ПРИЦЕЛ MINECRAFT", color = BountyPalette.text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                Text(
                    "Windows-версия не рисует поверх игры отдельный прицел и не внедряет дополнительные игровые файлы. В Minecraft Java Edition остаётся штатный прицел. Из игровых индикаторов Bounty Launcher доступны только Keyboard HUD, Mouse HUD и CPU HUD.",
                    color = BountyPalette.muted,
                    fontSize = 12.sp,
                    lineHeight = 19.sp
                )
            }
        }
    }
}

@Composable
fun DesktopAboutPage(
    storage: LauncherStoragePaths?,
    onOpenDirectory: (String) -> Unit,
    onReplayGuide: () -> Unit
) {
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(22.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        Text("О Bounty Launcher", color = BountyPalette.text, fontSize = 25.sp, fontWeight = FontWeight.Bold)
        Surface(
            Modifier.widthIn(max = 900.dp).fillMaxWidth(),
            color = BountyPalette.panel.copy(alpha = LocalPanelOpacityPercent.current / 100f),
            shape = RoundedCornerShape(16.dp),
            border = androidx.compose.foundation.BorderStroke(1.dp, BountyPalette.border)
        ) {
            Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("BOUNTY LAUNCHER", color = BountyPalette.text, fontSize = 14.sp, fontWeight = FontWeight.Bold)
                Text("Windows desktop · 1.0.53 · Minecraft Java Edition", color = BountyPalette.muted, fontSize = 11.sp)
                Text("Основа: Android-версия 1.0.53. Интерфейс адаптируется для мыши, клавиатуры, оконного режима и разных размеров экрана.", color = BountyPalette.muted, fontSize = 11.sp, lineHeight = 17.sp)
                OutlinedButton(onClick = onReplayGuide) {
                    Text("ПОВТОРИТЬ ОБУЧЕНИЕ", color = BountyPalette.text, fontSize = 9.sp)
                }
                if (storage != null) {
                    Text("Папка данных: ${storage.root}", color = BountyPalette.dim, fontSize = 9.sp)
                    OutlinedButton(onClick = { onOpenDirectory(storage.root) }) {
                        Text("ОТКРЫТЬ ПАПКУ ДАННЫХ", color = BountyPalette.text, fontSize = 9.sp)
                    }
                    OutlinedButton(onClick = { onOpenDirectory(storage.logs) }) {
                        Text("ОТКРЫТЬ ЛОГИ", color = BountyPalette.text, fontSize = 9.sp)
                    }
                }
            }
        }
    }
}

@Composable
fun DesktopAppearanceCard(
    settings: LauncherDesktopSettings,
    busy: Boolean,
    onChange: (LauncherDesktopSettings) -> Unit,
    onSave: () -> Unit
) {
    Surface(
        Modifier.fillMaxWidth(),
        color = BountyPalette.panel.copy(alpha = LocalPanelOpacityPercent.current / 100f),
        shape = RoundedCornerShape(16.dp),
        border = if (LocalCardOutlines.current) androidx.compose.foundation.BorderStroke(1.dp, BountyPalette.border) else null
    ) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(11.dp)) {
            Text("ОФОРМЛЕНИЕ", color = BountyPalette.text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Text("Плавные анимации", color = BountyPalette.text, fontSize = 11.sp, fontWeight = FontWeight.SemiBold)
                    Text("Переходы между разделами и экранами.", color = BountyPalette.muted, fontSize = 9.sp)
                }
                Switch(checked = settings.uiAnimations, onCheckedChange = { onChange(settings.copy(uiAnimations = it)) }, enabled = !busy)
            }
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Text("Контуры карточек", color = BountyPalette.text, fontSize = 11.sp, fontWeight = FontWeight.SemiBold)
                    Text("Тонкая граница вокруг панелей.", color = BountyPalette.muted, fontSize = 9.sp)
                }
                Switch(checked = settings.outlineOn, onCheckedChange = { onChange(settings.copy(outlineOn = it)) }, enabled = !busy)
            }
            Column(verticalArrangement = Arrangement.spacedBy(3.dp)) {
                Text("Масштаб интерфейса: ${settings.uiScalePercent}%", color = BountyPalette.text, fontSize = 10.sp)
                Slider(
                    value = settings.uiScalePercent.toFloat(),
                    onValueChange = { onChange(settings.copy(uiScalePercent = it.toInt().coerceIn(80, 130))) },
                    valueRange = 80f..130f,
                    steps = 9,
                    enabled = !busy
                )
            }
            Column(verticalArrangement = Arrangement.spacedBy(3.dp)) {
                Text("Непрозрачность панелей: ${settings.panelOpacityPercent}%", color = BountyPalette.text, fontSize = 10.sp)
                Slider(
                    value = settings.panelOpacityPercent.toFloat(),
                    onValueChange = { onChange(settings.copy(panelOpacityPercent = it.toInt().coerceIn(45, 100))) },
                    valueRange = 45f..100f,
                    steps = 10,
                    enabled = !busy
                )
            }
            Column(verticalArrangement = Arrangement.spacedBy(3.dp)) {
                Text("Затемнение фона: ${settings.backgroundDimPercent}%", color = BountyPalette.text, fontSize = 10.sp)
                Slider(
                    value = settings.backgroundDimPercent.toFloat(),
                    onValueChange = { onChange(settings.copy(backgroundDimPercent = it.toInt().coerceIn(0, 90))) },
                    valueRange = 0f..90f,
                    steps = 8,
                    enabled = !busy
                )
            }
            Button(
                onClick = onSave,
                enabled = !busy,
                colors = ButtonDefaults.buttonColors(containerColor = BountyPalette.white, contentColor = BountyPalette.ink)
            ) { Text("СОХРАНИТЬ ОФОРМЛЕНИЕ", fontSize = 9.sp, fontWeight = FontWeight.Bold) }
        }
    }
}

@Composable
fun DesktopWelcomeGuide(
    step: Int,
    onStepChange: (Int) -> Unit,
    onFinish: () -> Unit,
    onSkip: () -> Unit
) {
    val steps = listOf(
        "Добро пожаловать в Bounty Launcher" to "Это Windows-версия клиента, адаптированная под мышь, клавиатуру, окна и мониторы компьютера.",
        "Версии и профили" to "В разделе «Версии» выбирай Release, Snapshot, Beta и Alpha. Профили хранят игровые настройки отдельно друг от друга.",
        "Аккаунты" to "Подключи Microsoft-аккаунт или создай локальный профиль. Перед запуском проверь выбранный игровой профиль и аккаунт.",
        "Настройки и BL-Features" to "В настройках можно выбрать объём RAM, расположение файлов, графику и звук. В BL-Features доступны Keyboard HUD, Mouse HUD, CPU HUD и Photo Mode."
    )
    val current = steps[step.coerceIn(0, steps.lastIndex)]
    Dialog(onDismissRequest = onSkip) {
        Surface(
            Modifier.fillMaxWidth().widthIn(max = 560.dp),
            color = BountyPalette.panel,
            shape = RoundedCornerShape(20.dp),
            border = if (LocalCardOutlines.current) androidx.compose.foundation.BorderStroke(1.dp, BountyPalette.border) else null
        ) {
            Column(
                Modifier.padding(22.dp).verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(14.dp)
            ) {
                Text("ПЕРВЫЙ ЗАПУСК · ${step + 1} / ${steps.size}", color = BountyPalette.dim, fontSize = 10.sp, fontWeight = FontWeight.Bold)
                Text(current.first, color = BountyPalette.text, fontSize = 21.sp, fontWeight = FontWeight.Bold)
                Text(current.second, color = BountyPalette.muted, fontSize = 12.sp, lineHeight = 19.sp)
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                    TextButton(onClick = onSkip) { Text("ПРОПУСТИТЬ", color = BountyPalette.muted, fontSize = 9.sp) }
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        if (step > 0) {
                            OutlinedButton(onClick = { onStepChange(step - 1) }) {
                                Text("НАЗАД", color = BountyPalette.text, fontSize = 9.sp)
                            }
                        }
                        Button(
                            onClick = {
                                if (step >= steps.lastIndex) onFinish() else onStepChange(step + 1)
                            },
                            colors = ButtonDefaults.buttonColors(containerColor = BountyPalette.white, contentColor = BountyPalette.ink)
                        ) {
                            Text(if (step >= steps.lastIndex) "ГОТОВО" else "ДАЛЕЕ", fontSize = 9.sp, fontWeight = FontWeight.Bold)
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun DesktopSettingsStorageCard(
    settings: LauncherDesktopSettings,
    storage: LauncherStoragePaths?,
    busy: Boolean,
    onSettingsChange: (LauncherDesktopSettings) -> Unit,
    onSaveSettings: () -> Unit,
    onChooseStorage: () -> Unit,
    onOpenDirectory: (String) -> Unit
) {
    Surface(
        Modifier.fillMaxWidth(),
        color = BountyPalette.panel.copy(alpha = LocalPanelOpacityPercent.current / 100f),
        shape = RoundedCornerShape(16.dp),
        border = androidx.compose.foundation.BorderStroke(1.dp, BountyPalette.border)
    ) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Text("ПАМЯТЬ MINECRAFT", color = BountyPalette.text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
            Text(
                "Максимальная память передаётся Java-процессу Minecraft при следующем запуске. Выделяй не всю RAM компьютера — Windows и остальные приложения тоже используют память.",
                color = BountyPalette.muted,
                fontSize = 10.sp,
                lineHeight = 16.sp
            )
            Row(
                Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(6.dp)
            ) {
                listOf(1024, 2048, 3072, 4096, 6144, 8192, 12288, 16384, 24576).forEach { amount ->
                    val label = when {
                        amount % 1024 == 0 -> "${amount / 1024} GB"
                        else -> "${amount / 1024.0} GB"
                    }
                    if (settings.maximumRamMb == amount) {
                        Button(
                            onClick = { onSettingsChange(settings.copy(maximumRamMb = amount)) },
                            enabled = !busy,
                            contentPadding = PaddingValues(horizontal = 10.dp, vertical = 5.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = BountyPalette.white, contentColor = BountyPalette.ink)
                        ) { Text(label, fontSize = 9.sp) }
                    } else {
                        OutlinedButton(
                            onClick = { onSettingsChange(settings.copy(maximumRamMb = amount)) },
                            enabled = !busy,
                            contentPadding = PaddingValues(horizontal = 10.dp, vertical = 5.dp)
                        ) { Text(label, color = BountyPalette.muted, fontSize = 9.sp) }
                    }
                }
            }
            Button(
                onClick = onSaveSettings,
                enabled = !busy,
                colors = ButtonDefaults.buttonColors(containerColor = BountyPalette.white, contentColor = BountyPalette.ink)
            ) { Text("СОХРАНИТЬ ПАМЯТЬ", fontSize = 9.sp, fontWeight = FontWeight.Bold) }
            Spacer(Modifier.height(2.dp))
            Text("РАСПОЛОЖЕНИЕ ФАЙЛОВ", color = BountyPalette.text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
            Text(storage?.root ?: "Папка хранения ещё не создана.", color = BountyPalette.dim, fontSize = 9.sp)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick = onChooseStorage, enabled = !busy) {
                    Text("ИЗМЕНИТЬ ДИСК / ПАПКУ", color = BountyPalette.text, fontSize = 9.sp)
                }
                if (storage != null) {
                    OutlinedButton(onClick = { onOpenDirectory(storage.root) }) {
                        Text("ОТКРЫТЬ", color = BountyPalette.text, fontSize = 9.sp)
                    }
                }
            }
            if (storage != null) {
                StoragePathRow("Minecraft и версии", storage.gameRoot, onOpenDirectory)
                StoragePathRow("Библиотеки", storage.libraries, onOpenDirectory)
                StoragePathRow("Игровые ресурсы", storage.assets, onOpenDirectory)
                StoragePathRow("Java Runtime", storage.runtimes, onOpenDirectory)
                StoragePathRow("Профили и миры", storage.instances, onOpenDirectory)
                StoragePathRow("Логи", storage.logs, onOpenDirectory)
            }
            Text(
                "При смене места хранения данные сначала копируются в новую папку Bounty Launcher. Старый каталог не удаляется автоматически.",
                color = BountyPalette.dim,
                fontSize = 9.sp,
                lineHeight = 14.sp
            )
        }
    }
}

@Composable
private fun StoragePathRow(label: String, path: String, onOpen: (String) -> Unit) {
    Row(
        Modifier.fillMaxWidth(),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(label, color = BountyPalette.text, fontSize = 10.sp)
            Text(path, color = BountyPalette.dim, fontSize = 8.sp)
        }
        TextButton(onClick = { onOpen(path) }) {
            Text("ОТКРЫТЬ", color = BountyPalette.muted, fontSize = 8.sp)
        }
    }
}

private fun fileSafeSegment(value: String): String =
    value.trim().replace(Regex("[^A-Za-z0-9._-]"), "_").take(80)
