package com.israadev.nuxlauncher.ui.screens

import android.app.ActivityManager
import android.content.Context
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Slider
import androidx.compose.material3.Switch
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.*
import kotlinx.coroutines.withContext
import kotlinx.coroutines.launch
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.Dispatchers
import com.israadev.nuxlauncher.core.models.Instance
import com.israadev.nuxlauncher.core.instance.InstanceManager
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.Lifecycle
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.DisposableEffect
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.roundToInt
import com.israadev.nuxlauncher.core.settings.BLGraphicsConfig
import com.israadev.nuxlauncher.core.settings.BLGraphicsPrefs
import com.israadev.nuxlauncher.core.settings.SettingsManager

@Composable
fun BLFpsSettingsScreen(onNavigateBack: () -> Unit, modifier: Modifier = Modifier, instance: Instance? = null) {
    val context = LocalContext.current
    val settings by SettingsManager.settings.collectAsState()
    var config by remember(context) { mutableStateOf(BLGraphicsPrefs.load(context)) }
    val lifecycleOwner = LocalLifecycleOwner.current
    val scope = rememberCoroutineScope()
    var optionsWriteJob by remember(instance?.id) { mutableStateOf<Job?>(null) }
    fun writeSelectedInstance(next: BLGraphicsConfig) {
        val target = instance ?: return
        optionsWriteJob?.cancel()
        optionsWriteJob = scope.launch {
            delay(180)
            val success = withContext(Dispatchers.IO) {
                runCatching {
                    val gameDir = InstanceManager.getInstanceGameDir(context, target)
                    BLGraphicsPrefs.writeOptions(gameDir, next)
                }.getOrDefault(false)
            }
            if (!success) {
                android.util.Log.w("BL-CLIENT-FPS", "Не удалось записать профиль Minecraft в options.txt")
            }
        }
    }
    DisposableEffect(lifecycleOwner, instance?.id) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_RESUME && instance != null) {
                scope.launch {
                    val synced = withContext(Dispatchers.IO) {
                        runCatching {
                            val gameDir = InstanceManager.getInstanceGameDir(context, instance)
                            BLGraphicsPrefs.readOptions(context, gameDir)
                        }.getOrNull()
                    }
                    if (synced != null) {
                        config = synced
                        BLGraphicsPrefs.save(context, synced)
                    }
                }
            }
        }
        lifecycleOwner.lifecycle.addObserver(observer)
        onDispose { lifecycleOwner.lifecycle.removeObserver(observer) }
    }
    val shape = RoundedCornerShape(16.dp)
    fun update(next: BLGraphicsConfig) {
        val updated = next.copy(preset = "custom")
        config = updated
        BLGraphicsPrefs.save(context, updated)
        writeSelectedInstance(updated)
    }
    fun profile(id: String) {
        val updated = BLGraphicsPrefs.profile(context, id)
        config = updated
        BLGraphicsPrefs.save(context, updated)
        writeSelectedInstance(updated)
    }
    fun updateSystem(next: com.israadev.nuxlauncher.core.models.LauncherSettings) =
        SettingsManager.updateSettings(context, next)
    val maxRam = remember(context) {
        val info = ActivityManager.MemoryInfo()
        (context.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager).getMemoryInfo(info)
        ((info.totalMem / (1024L * 1024L)) * .62f).toInt().coerceIn(1024, 6144)
    }

    Column(modifier.fillMaxSize().background(Color(0xFF080A0D))
        .verticalScroll(rememberScrollState()).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(11.dp)) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("FPS", color = Color.White, fontWeight = FontWeight.ExtraBold, fontSize = 22.sp)
                Text("Производительность и графика Minecraft", color = Color(0xFFADB6C1), fontSize = 11.sp)
            }
            BLBackAction(onNavigateBack)
        }

        Column(Modifier.fillMaxWidth().blLiquidGlass(shape).padding(13.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
            Text("ПРОФИЛЬ ИГРЫ", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                BLFpsChip("Авто", config.preset == "auto") { profile("auto") }
                BLFpsChip("Макс. FPS", config.preset == "performance") { profile("performance") }
                BLFpsChip("Баланс", config.preset == "balanced") { profile("balanced") }
                BLFpsChip("Качество", config.preset == "quality") { profile("quality") }
            }
            Text(when(config.preset) {
                "auto" -> "Автоподбор для телефона по объёму оперативной памяти. Стартовый ориентир — стабильные 60 FPS."
                "performance" -> "Приоритет частоте кадров: короткая прорисовка и минимум тяжёлых эффектов."
                "balanced" -> "Баланс чёткости, дальности мира и плавности."
                "quality" -> "Больше деталей и дальность обзора. Нагрузка на устройство выше."
                else -> "Пользовательский профиль. Изменения ниже сохраняются автоматически."
            }, color = Color(0xFFADB6C1), fontSize = 10.sp, lineHeight = 14.sp)
        }

        Column(Modifier.fillMaxWidth().blLiquidGlass(shape).padding(13.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("ЧАСТОТА КАДРОВ", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            Text(if (config.fpsLimit >= 260) "Без ограничения FPS" else "Лимит: ${config.fpsLimit} FPS",
                color = Color.White, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
            Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                listOf(30, 45, 60, 90, 120, 144, 260).forEach { cap ->
                    BLFpsChip(if (cap == 260) "Без лимита" else "$cap", config.fpsLimit == cap) {
                        update(config.copy(fpsLimit = cap))
                    }
                }
            }
            Text("Для телефона рекомендуем 60 FPS: это помогает снизить нагрев и удерживать плавность.",
                color = Color(0xFFADB6C1), fontSize = 10.sp)
            BLThinDivider()
            Text("Масштаб рендера: ${settings.resolutionRatio}%", color = Color.White, fontSize = 11.sp)
            Slider(settings.resolutionRatio.toFloat().coerceIn(40f,125f),
                { updateSystem(settings.copy(resolutionRatio = it.roundToInt().coerceIn(40,125))) }, valueRange = 40f..125f)
        }

        Column(Modifier.fillMaxWidth().blLiquidGlass(shape).padding(13.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
            Text("ДАЛЬНОСТЬ МИРА", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            Text("Прорисовка: ${config.renderDistance} чанков", color = Color.White, fontSize = 11.sp)
            Slider(config.renderDistance.toFloat(), { update(config.copy(renderDistance = it.roundToInt().coerceIn(2,32))) }, valueRange = 2f..32f, steps = 29)
            BLThinDivider()
            Text("Симуляция: ${config.simulationDistance} чанков", color = Color.White, fontSize = 11.sp)
            Slider(config.simulationDistance.toFloat(), { update(config.copy(simulationDistance = it.roundToInt().coerceIn(5,32))) }, valueRange = 5f..32f, steps = 26)
        }

        Column(Modifier.fillMaxWidth().blLiquidGlass(shape).padding(13.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
            Text("КАЧЕСТВО ГРАФИКИ", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            Text("Режим", color = Color(0xFFADB6C1), fontSize = 10.sp)
            Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                BLFpsChip("Быстрая", config.graphicsPreset == "fast") { update(config.copy(graphicsPreset = "fast")) }
                BLFpsChip("Детальная", config.graphicsPreset == "fancy") { update(config.copy(graphicsPreset = "fancy")) }
            }
            BLThinDivider()
            Text("Облака", color = Color(0xFFADB6C1), fontSize = 10.sp)
            Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                BLFpsChip("Выкл.", config.clouds == "off") { update(config.copy(clouds = "off")) }
                BLFpsChip("Быстрые", config.clouds == "fast") { update(config.copy(clouds = "fast")) }
                BLFpsChip("Детальные", config.clouds == "fancy") { update(config.copy(clouds = "fancy")) }
            }
            BLThinDivider()
            Text("Частицы", color = Color(0xFFADB6C1), fontSize = 10.sp)
            Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                BLFpsChip("Все", config.particles == 0) { update(config.copy(particles = 0)) }
                BLFpsChip("Меньше", config.particles == 1) { update(config.copy(particles = 1)) }
                BLFpsChip("Минимум", config.particles == 2) { update(config.copy(particles = 2)) }
            }
        }

        Column(Modifier.fillMaxWidth().blLiquidGlass(shape).padding(13.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
            Text("ГРАФИЧЕСКИЙ ДВИЖОК", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            Text("Выбор рендерера и графического API. Эти параметры больше не находятся в общих настройках.",
                color = Color(0xFFADB6C1), fontSize = 10.sp, lineHeight = 14.sp)
            Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                listOf(
                    "auto" to "Авто",
                    "krypton" to "Krypton",
                    "mobileglues" to "MobileGlues",
                    "ltw" to "LTW",
                    "gl4es" to "GL4ES",
                    "zink" to "Zink",
                    "freedreno" to "Freedreno"
                ).forEach { (id, label) ->
                    BLFpsChip(label, settings.selectedRenderer == id) {
                        updateSystem(settings.copy(selectedRenderer = id))
                    }
                }
            }
            BLThinDivider()
            Text("ГРАФИЧЕСКИЙ API", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 11.sp)
            Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                listOf("DEFAULT" to "Авто", "OPENGL" to "OpenGL", "VULKAN" to "Vulkan").forEach { (id, label) ->
                    BLFpsChip(label, settings.graphicsApi == id) {
                        updateSystem(settings.copy(graphicsApi = id))
                    }
                }
            }
            BLThinDivider()
            Text("ДРАЙВЕР VULKAN", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 11.sp)
            Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                listOf("auto" to "Авто", "system" to "Системный", "turnip" to "Turnip").forEach { (id, label) ->
                    BLFpsChip(label, settings.vulkanDriver == id) {
                        updateSystem(settings.copy(vulkanDriver = id))
                    }
                }
            }
            if (settings.selectedRenderer == "zink") {
                BLThinDivider()
                BLToggleRow("Системный драйвер для Zink", "Использовать встроенный Vulkan-драйвер телефона.", settings.zinkPreferSystemDriver) {
                    updateSystem(settings.copy(zinkPreferSystemDriver = it))
                }
                BLThinDivider()
                BLToggleRow("V-Sync для Zink", "Синхронизация кадров для рендерера Zink.", settings.vsyncInZink) {
                    updateSystem(settings.copy(vsyncInZink = it))
                }
            }
        }

        Column(Modifier.fillMaxWidth().blLiquidGlass(shape).padding(13.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
            Text("ЭФФЕКТЫ И ДЕТАЛИ", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            BLToggleRow("Мягкое освещение", "Сглаженное освещение блоков.", config.smoothLighting) { update(config.copy(smoothLighting = it)) }
            BLThinDivider()
            BLToggleRow("Тени сущностей", "Тени мобов и других существ.", config.entityShadows) { update(config.copy(entityShadows = it)) }
            BLThinDivider()
            BLToggleRow("Вертикальная синхронизация", "Уменьшает разрывы изображения.", config.vsync) { update(config.copy(vsync = it)) }
            BLThinDivider()
            Text("MipMap: ${config.mipmapLevels}", color = Color.White, fontSize = 11.sp)
            Slider(config.mipmapLevels.toFloat(), { update(config.copy(mipmapLevels = it.roundToInt().coerceIn(0,4))) }, valueRange = 0f..4f, steps = 3)
            BLThinDivider()
            Text("Дальность сущностей: ${config.entityDistancePercent}%", color = Color.White, fontSize = 11.sp)
            Slider(config.entityDistancePercent.toFloat(), { update(config.copy(entityDistancePercent = it.roundToInt().coerceIn(50,200))) }, valueRange = 50f..200f, steps = 29)
            BLThinDivider()
            Text("Смешивание биомов: ${config.biomeBlendRadius}", color = Color.White, fontSize = 11.sp)
            Slider(config.biomeBlendRadius.toFloat(), { update(config.copy(biomeBlendRadius = it.roundToInt().coerceIn(0,7))) }, valueRange = 0f..7f, steps = 6)
        }

        Column(Modifier.fillMaxWidth().blLiquidGlass(shape).padding(13.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
            Text("ПАМЯТЬ И СИСТЕМА", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            Text("Память Minecraft: ${settings.ramMb} МБ", color = Color.White, fontSize = 11.sp)
            Slider(settings.ramMb.toFloat().coerceIn(512f,maxRam.toFloat()),
                { updateSystem(settings.copy(ramMb = it.roundToInt().coerceIn(512,maxRam))) }, valueRange = 512f..maxRam.toFloat())
            BLToggleRow("Счётчик FPS", "Показывать частоту кадров в игре.", settings.showFpsHud) { updateSystem(settings.copy(showFpsHud = it)) }
            BLThinDivider()
            BLToggleRow("Автооптимизация", "Использовать мобильные параметры при запуске.", settings.autoOptimizeMinecraft) { updateSystem(settings.copy(autoOptimizeMinecraft = it)) }
            BLThinDivider()
            BLToggleRow("Стабильная производительность", "Снижать резкие пики нагрузки, если поддерживается.", settings.sustainedPerformanceMode) { updateSystem(settings.copy(sustainedPerformanceMode = it)) }
            BLThinDivider()
            BLToggleRow("Ограничить экран до 60 Гц", "Снизить нагрев и расход батареи.", settings.lockRefresh60) { updateSystem(settings.copy(lockRefresh60 = it)) }
            BLThinDivider()
            BLToggleRow("Энергосбережение", "Использовать более лёгкие параметры.", settings.powerSaverMode) { updateSystem(settings.copy(powerSaverMode = it)) }
        }

        Text("Профиль записывается в Minecraft перед запуском. После возврата из игры текущие параметры читаются обратно из options.txt; часть эффектов применяется после перезапуска.",
            color = Color(0xFF89929E), fontSize = 10.sp, lineHeight = 14.sp)
    }
}

@Composable
private fun BLFpsChip(label: String, selected: Boolean, onClick: () -> Unit) {
    val shape = RoundedCornerShape(10.dp)
    Box(Modifier.clip(shape).background(if (selected) Color.White else Color(0xFF20252D), shape)
        .border(1.dp, if (selected) Color.White else Color(0xFF39414B), shape)
        .clickable(onClick = onClick).padding(horizontal = 12.dp, vertical = 9.dp)) {
        Text(label, color = if (selected) Color(0xFF090B0E) else Color.White, fontSize = 10.sp, fontWeight = FontWeight.Bold, maxLines = 1)
    }
}

@Composable
internal fun BLToggleRow(title: String, description: String, checked: Boolean, onCheckedChange: (Boolean) -> Unit) {
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f).padding(end = 10.dp), verticalArrangement = Arrangement.spacedBy(3.dp)) {
            Text(title, color = Color.White, fontWeight = FontWeight.SemiBold, fontSize = 13.sp)
            Text(description, color = Color(0xFFADB6C1), fontSize = 10.sp, lineHeight = 14.sp)
        }
        Switch(checked = checked, onCheckedChange = onCheckedChange)
    }
}

@Composable
internal fun BLBackAction(onClick: () -> Unit) {
    Box(Modifier.clip(RoundedCornerShape(10.dp)).blLiquidGlass(RoundedCornerShape(10.dp), selected = true)
        .clickable(onClick = onClick).padding(horizontal = 15.dp, vertical = 9.dp)) {
        Text("Назад", color = Color.White, fontSize = 11.sp, fontWeight = FontWeight.Bold)
    }
}

@Composable
internal fun BLThinDivider() {
    Box(Modifier.fillMaxWidth().height(1.dp).background(Color.White.copy(alpha = 0.10f)))
}
