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
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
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

private object DesktopPagePalette {
    val panel = Color(0xFF14181E)
    val border = Color(0xFF303844)
    val text = Color(0xFFF4F6F8)
    val muted = Color(0xFFA8B2BE)
    val dim = Color(0xFF778391)
    val white = Color(0xFFFFFFFF)
    val ink = Color(0xFF101419)
}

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
        Text("Управление", color = DesktopPagePalette.text, fontSize = 25.sp, fontWeight = FontWeight.Bold)
        Text(
            profileName?.let { "Клавиши сохраняются отдельно в options.txt профиля «$it»." }
                ?: "Сначала создай или выбери профиль Minecraft.",
            color = DesktopPagePalette.muted,
            fontSize = 12.sp
        )
        Surface(
            Modifier.widthIn(max = 920.dp).fillMaxWidth(),
            color = DesktopPagePalette.panel,
            shape = RoundedCornerShape(16.dp),
            border = androidx.compose.foundation.BorderStroke(1.dp, DesktopPagePalette.border)
        ) {
            Column(Modifier.padding(17.dp), verticalArrangement = Arrangement.spacedBy(11.dp)) {
                Text("КЛАВИАТУРА И МЫШЬ", color = DesktopPagePalette.text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                Text(
                    "Изменения записываются в настройки выбранного профиля Minecraft. Укажи клавишу (например W, Space, Shift, F1) или кнопку мыши (Mouse1/Mouse2).",
                    color = DesktopPagePalette.muted,
                    fontSize = 11.sp,
                    lineHeight = 17.sp
                )
                bindings.forEach { binding ->
                    Row(
                        Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        Text(binding.label, color = DesktopPagePalette.text, fontSize = 11.sp, modifier = Modifier.weight(1f))
                        OutlinedTextField(
                            value = binding.key,
                            onValueChange = { onBindingChange(binding.copy(key = it)) },
                            enabled = enabled,
                            singleLine = true,
                            keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.None),
                            modifier = Modifier.widthIn(min = 150.dp, max = 230.dp),
                            textStyle = TextStyle(color = DesktopPagePalette.text, fontSize = 11.sp)
                        )
                    }
                }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(
                        onClick = onSave,
                        enabled = enabled,
                        colors = ButtonDefaults.buttonColors(containerColor = DesktopPagePalette.white, contentColor = DesktopPagePalette.ink)
                    ) { Text("СОХРАНИТЬ КЛАВИШИ", fontSize = 10.sp, fontWeight = FontWeight.Bold) }
                    OutlinedButton(onClick = onReset, enabled = enabled) {
                        Text("ПО УМОЛЧАНИЮ", color = DesktopPagePalette.muted, fontSize = 10.sp)
                    }
                }
                if (status.isNotBlank()) Text(status, color = DesktopPagePalette.dim, fontSize = 10.sp)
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
        "Без рамки на весь монитор" to "borderless",
        "Окно 16:9" to "16:9",
        "Окно 16:10" to "16:10",
        "Окно 4:3" to "4:3"
    )
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(22.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        Text("Растягивание и окно игры", color = DesktopPagePalette.text, fontSize = 25.sp, fontWeight = FontWeight.Bold)
        Text(
            "Настройка применяется к окну Minecraft Java Edition после запуска. Для режима без рамки используется рабочая область монитора; исходные стиль и размер окна сохраняются для возврата.",
            color = DesktopPagePalette.muted,
            fontSize = 12.sp,
            lineHeight = 18.sp
        )
        Surface(
            Modifier.widthIn(max = 900.dp).fillMaxWidth(),
            color = DesktopPagePalette.panel,
            shape = RoundedCornerShape(16.dp),
            border = androidx.compose.foundation.BorderStroke(1.dp, DesktopPagePalette.border)
        ) {
            Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                Text("РЕЖИМ ОКНА", color = DesktopPagePalette.text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                modes.forEach { (label, value) ->
                    if (settings.windowMode == value) {
                        Button(
                            onClick = { onChange(settings.copy(windowMode = value)) },
                            enabled = enabled,
                            modifier = Modifier.fillMaxWidth(),
                            contentPadding = PaddingValues(horizontal = 12.dp, vertical = 10.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = DesktopPagePalette.white, contentColor = DesktopPagePalette.ink)
                        ) { Text(label, fontSize = 11.sp) }
                    } else {
                        OutlinedButton(
                            onClick = { onChange(settings.copy(windowMode = value)) },
                            enabled = enabled,
                            modifier = Modifier.fillMaxWidth(),
                            contentPadding = PaddingValues(horizontal = 12.dp, vertical = 10.dp)
                        ) { Text(label, color = DesktopPagePalette.muted, fontSize = 11.sp) }
                    }
                }
                Button(
                    onClick = onSave,
                    enabled = enabled,
                    colors = ButtonDefaults.buttonColors(containerColor = DesktopPagePalette.white, contentColor = DesktopPagePalette.ink)
                ) { Text("СОХРАНИТЬ РЕЖИМ", fontSize = 10.sp, fontWeight = FontWeight.Bold) }
                if (status.isNotBlank()) Text(status, color = DesktopPagePalette.dim, fontSize = 10.sp)
                Text(
                    "Это управление размером и стилем окна Windows. Оно не подменяет аппаратное масштабирование видеодрайвера NVIDIA, AMD или Intel.",
                    color = DesktopPagePalette.dim,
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
    onOpen: (String) -> Unit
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
        Text("Файлы Minecraft", color = DesktopPagePalette.text, fontSize = 25.sp, fontWeight = FontWeight.Bold)
        Text(
            "Папки принадлежат выбранному профилю и создаются при открытии, если их ещё нет. Миры, resource packs и datapacks поддерживаются самим Minecraft. Моды и шейдеры требуют отдельного совместимого загрузчика; этот экран не устанавливает сторонние файлы.",
            color = DesktopPagePalette.muted,
            fontSize = 12.sp,
            lineHeight = 18.sp
        )
        if (profileRoot == null) {
            Surface(
                Modifier.fillMaxWidth(),
                color = DesktopPagePalette.panel,
                shape = RoundedCornerShape(14.dp),
                border = androidx.compose.foundation.BorderStroke(1.dp, DesktopPagePalette.border)
            ) {
                Text(
                    "Выбери профиль в разделе «Версии», чтобы открыть его игровые папки.",
                    color = DesktopPagePalette.muted,
                    modifier = Modifier.padding(18.dp),
                    fontSize = 12.sp
                )
            }
        } else {
            folders.forEach { (title, path, detail) ->
                Surface(
                    Modifier.fillMaxWidth(),
                    color = DesktopPagePalette.panel,
                    shape = RoundedCornerShape(14.dp),
                    border = androidx.compose.foundation.BorderStroke(1.dp, DesktopPagePalette.border)
                ) {
                    Column(Modifier.padding(15.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        Text(title, color = DesktopPagePalette.text, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                        Text(detail, color = DesktopPagePalette.muted, fontSize = 10.sp)
                        Text(path, color = DesktopPagePalette.dim, fontSize = 9.sp)
                        OutlinedButton(onClick = { onOpen(path) }) {
                            Text("ОТКРЫТЬ ПАПКУ", color = DesktopPagePalette.text, fontSize = 9.sp)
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
        Text("Прицел", color = DesktopPagePalette.text, fontSize = 25.sp, fontWeight = FontWeight.Bold)
        Surface(
            Modifier.widthIn(max = 900.dp).fillMaxWidth(),
            color = DesktopPagePalette.panel,
            shape = RoundedCornerShape(16.dp),
            border = androidx.compose.foundation.BorderStroke(1.dp, DesktopPagePalette.border)
        ) {
            Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                Text("СТАНДАРТНЫЙ ПРИЦЕЛ MINECRAFT", color = DesktopPagePalette.text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                Text(
                    "Windows-версия не рисует поверх игры отдельный прицел и не внедряет дополнительные игровые файлы. В Minecraft Java Edition остаётся штатный прицел. Из игровых индикаторов Bounty Launcher доступны только Keyboard HUD, Mouse HUD и CPU HUD.",
                    color = DesktopPagePalette.muted,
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
    onOpenDirectory: (String) -> Unit
) {
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(22.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        Text("О Bounty Launcher", color = DesktopPagePalette.text, fontSize = 25.sp, fontWeight = FontWeight.Bold)
        Surface(
            Modifier.widthIn(max = 900.dp).fillMaxWidth(),
            color = DesktopPagePalette.panel,
            shape = RoundedCornerShape(16.dp),
            border = androidx.compose.foundation.BorderStroke(1.dp, DesktopPagePalette.border)
        ) {
            Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("BOUNTY LAUNCHER", color = DesktopPagePalette.text, fontSize = 14.sp, fontWeight = FontWeight.Bold)
                Text("Windows desktop · 1.0.53 · Minecraft Java Edition", color = DesktopPagePalette.muted, fontSize = 11.sp)
                Text("Основа переноса: Android BL-Client 1.0.53. Интерфейс адаптируется для мыши, клавиатуры, оконного режима и разных размеров экрана.", color = DesktopPagePalette.muted, fontSize = 11.sp, lineHeight = 17.sp)
                if (storage != null) {
                    Text("Папка данных: ${storage.root}", color = DesktopPagePalette.dim, fontSize = 9.sp)
                    OutlinedButton(onClick = { onOpenDirectory(storage.root) }) {
                        Text("ОТКРЫТЬ ПАПКУ ДАННЫХ", color = DesktopPagePalette.text, fontSize = 9.sp)
                    }
                    OutlinedButton(onClick = { onOpenDirectory(storage.logs) }) {
                        Text("ОТКРЫТЬ ЛОГИ", color = DesktopPagePalette.text, fontSize = 9.sp)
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
        color = DesktopPagePalette.panel,
        shape = RoundedCornerShape(16.dp),
        border = androidx.compose.foundation.BorderStroke(1.dp, DesktopPagePalette.border)
    ) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Text("ПАМЯТЬ MINECRAFT", color = DesktopPagePalette.text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
            Text(
                "Максимальная память передаётся Java-процессу Minecraft при следующем запуске. Выделяй не всю RAM компьютера — Windows и остальные приложения тоже используют память.",
                color = DesktopPagePalette.muted,
                fontSize = 10.sp,
                lineHeight = 16.sp
            )
            Row(
                Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(6.dp)
            ) {
                listOf(2048, 3072, 4096, 6144, 8192, 12288, 16384, 24576).forEach { amount ->
                    val label = when {
                        amount % 1024 == 0 -> "${amount / 1024} GB"
                        else -> "${amount / 1024.0} GB"
                    }
                    if (settings.maximumRamMb == amount) {
                        Button(
                            onClick = { onSettingsChange(settings.copy(maximumRamMb = amount)) },
                            enabled = !busy,
                            contentPadding = PaddingValues(horizontal = 10.dp, vertical = 5.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = DesktopPagePalette.white, contentColor = DesktopPagePalette.ink)
                        ) { Text(label, fontSize = 9.sp) }
                    } else {
                        OutlinedButton(
                            onClick = { onSettingsChange(settings.copy(maximumRamMb = amount)) },
                            enabled = !busy,
                            contentPadding = PaddingValues(horizontal = 10.dp, vertical = 5.dp)
                        ) { Text(label, color = DesktopPagePalette.muted, fontSize = 9.sp) }
                    }
                }
            }
            Button(
                onClick = onSaveSettings,
                enabled = !busy,
                colors = ButtonDefaults.buttonColors(containerColor = DesktopPagePalette.white, contentColor = DesktopPagePalette.ink)
            ) { Text("СОХРАНИТЬ ПАМЯТЬ", fontSize = 9.sp, fontWeight = FontWeight.Bold) }
            Spacer(Modifier.height(2.dp))
            Text("РАСПОЛОЖЕНИЕ ФАЙЛОВ", color = DesktopPagePalette.text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
            Text(storage?.root ?: "Папка хранения ещё не создана.", color = DesktopPagePalette.dim, fontSize = 9.sp)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick = onChooseStorage, enabled = !busy) {
                    Text("ИЗМЕНИТЬ ДИСК / ПАПКУ", color = DesktopPagePalette.text, fontSize = 9.sp)
                }
                if (storage != null) {
                    OutlinedButton(onClick = { onOpenDirectory(storage.root) }) {
                        Text("ОТКРЫТЬ", color = DesktopPagePalette.text, fontSize = 9.sp)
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
                color = DesktopPagePalette.dim,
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
            Text(label, color = DesktopPagePalette.text, fontSize = 10.sp)
            Text(path, color = DesktopPagePalette.dim, fontSize = 8.sp)
        }
        TextButton(onClick = { onOpen(path) }) {
            Text("ОТКРЫТЬ", color = DesktopPagePalette.muted, fontSize = 8.sp)
        }
    }
}

private fun fileSafeSegment(value: String): String =
    value.trim().replace(Regex("[^A-Za-z0-9._-]"), "_").take(80)
