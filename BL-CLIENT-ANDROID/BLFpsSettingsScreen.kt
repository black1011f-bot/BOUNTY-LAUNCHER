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
import androidx.compose.material3.LocalTextStyle
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.*
import androidx.compose.runtime.CompositionLocalProvider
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
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.roundToInt
import com.israadev.nuxlauncher.core.settings.BLGraphicsConfig
import com.israadev.nuxlauncher.core.settings.BLGraphicsPrefs
import com.israadev.nuxlauncher.core.settings.SettingsManager

private object BLFpsGlass {
    val Background = Color(0xFF050505)
    val Card = Color(0xFF141414)
    val Nested = Color(0xFF292929)
    val Border = Color(0xFFBDBDBD)
    val Primary = Color(0xFFFFFFFF)
    val Secondary = Color(0xFFBDBDBD)
    val Button = Color(0xFFFFFFFF)
    val ButtonText = Color(0xFF050505)
}

private fun Modifier.blFpsGlass(shape: RoundedCornerShape): Modifier = this
    .clip(shape)
    .background(
        Brush.verticalGradient(
            listOf(
                Color.White.copy(alpha = 0.035f),
                BLFpsGlass.Card,
                BLFpsGlass.Card.copy(alpha = 0.96f)
            )
        ),
        shape
    )
    .border(1.dp, BLFpsGlass.Border.copy(alpha = 0.26f), shape)

@Composable
private fun rememberFpsBaloo2(): FontFamily {
    val context = LocalContext.current
    return remember(context) {
        FontFamily(android.graphics.Typeface.createFromAsset(context.assets, "fonts/Baloo2.ttf"))
    }
}

@Composable
private fun blFpsSliderColors() = SliderDefaults.colors(
    thumbColor = BLFpsGlass.Primary,
    activeTrackColor = BLFpsGlass.Primary,
    inactiveTrackColor = BLFpsGlass.Border.copy(alpha = 0.30f),
    activeTickColor = BLFpsGlass.ButtonText,
    inactiveTickColor = BLFpsGlass.Secondary.copy(alpha = 0.36f)
)

@Composable
fun BLFpsSettingsScreen(onNavigateBack: () -> Unit, modifier: Modifier = Modifier, instance: Instance? = null) {
    val context = LocalContext.current
    val settings by SettingsManager.settings.collectAsState()
    var config by remember(context, instance?.id) { mutableStateOf(BLGraphicsPrefs.load(context)) }
    val sharedGraphicsConfig by BLGraphicsPrefs.changes.collectAsState()
    LaunchedEffect(sharedGraphicsConfig) {
        sharedGraphicsConfig?.let { shared ->
            if (shared != config) config = shared
        }
    }
    val lifecycleOwner = LocalLifecycleOwner.current
    val scope = rememberCoroutineScope()
    var optionsWriteJob by remember(instance?.id) { mutableStateOf<Job?>(null) }

    LaunchedEffect(instance?.id) {
        val target = instance ?: return@LaunchedEffect
        val synced = withContext(Dispatchers.IO) {
            runCatching {
                SettingsManager.syncFromDisk()
                val gameDir = InstanceManager.getInstanceGameDir(context, target)
                BLGraphicsPrefs.readOptions(context, gameDir)
            }.getOrNull()
        }
        if (synced != null) {
            config = synced
            BLGraphicsPrefs.save(context, synced)
        }
    }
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
                            SettingsManager.syncFromDisk()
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

    val fpsFont = rememberFpsBaloo2()
    CompositionLocalProvider(LocalTextStyle provides LocalTextStyle.current.copy(fontFamily = fpsFont)) {
    Column(modifier.fillMaxSize().background(BLFpsGlass.Background)
        .verticalScroll(rememberScrollState()).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(11.dp)) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("FPS", color = Color.White, fontWeight = FontWeight.ExtraBold, fontSize = 22.sp)
                Text("Производительность и графика Minecraft", color = BLFpsGlass.Secondary, fontSize = 11.sp)
            }
            BLBackAction(onNavigateBack)
        }

        Column(Modifier.fillMaxWidth().blFpsGlass(shape).padding(13.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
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
            }, color = BLFpsGlass.Secondary, fontSize = 10.sp, lineHeight = 14.sp)
        }

        Column(Modifier.fillMaxWidth().blFpsGlass(shape).padding(13.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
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
                color = BLFpsGlass.Secondary, fontSize = 10.sp)
            BLThinDivider()
            Text("Масштаб рендера: ${settings.resolutionRatio}%", color = Color.White, fontSize = 11.sp)
            Slider(settings.resolutionRatio.toFloat().coerceIn(40f,125f),
                { updateSystem(settings.copy(resolutionRatio = it.roundToInt().coerceIn(40,125))) }, valueRange = 40f..125f, colors = blFpsSliderColors())
        }

        Column(Modifier.fillMaxWidth().blFpsGlass(shape).padding(13.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
            Text("ДАЛЬНОСТЬ МИРА", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            Text("Прорисовка: ${config.renderDistance} чанков", color = Color.White, fontSize = 11.sp)
            Slider(config.renderDistance.toFloat(), { update(config.copy(renderDistance = it.roundToInt().coerceIn(2,32))) }, valueRange = 2f..32f, steps = 29, colors = blFpsSliderColors())
            BLThinDivider()
            Text("Симуляция: ${config.simulationDistance} чанков", color = Color.White, fontSize = 11.sp)
            Slider(config.simulationDistance.toFloat(), { update(config.copy(simulationDistance = it.roundToInt().coerceIn(5,32))) }, valueRange = 5f..32f, steps = 26, colors = blFpsSliderColors())
        }

        Column(Modifier.fillMaxWidth().blFpsGlass(shape).padding(13.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
            Text("КАЧЕСТВО ГРАФИКИ", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            Text("Режим", color = BLFpsGlass.Secondary, fontSize = 10.sp)
            Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                BLFpsChip("Быстрая", config.graphicsPreset == "fast") { update(config.copy(graphicsPreset = "fast")) }
                BLFpsChip("Детальная", config.graphicsPreset == "fancy") { update(config.copy(graphicsPreset = "fancy")) }
            }
            BLThinDivider()
            Text("Облака", color = BLFpsGlass.Secondary, fontSize = 10.sp)
            Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                BLFpsChip("Выкл.", config.clouds == "off") { update(config.copy(clouds = "off")) }
                BLFpsChip("Быстрые", config.clouds == "fast") { update(config.copy(clouds = "fast")) }
                BLFpsChip("Детальные", config.clouds == "fancy") { update(config.copy(clouds = "fancy")) }
            }
            BLThinDivider()
            Text("Частицы", color = BLFpsGlass.Secondary, fontSize = 10.sp)
            Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                BLFpsChip("Все", config.particles == 0) { update(config.copy(particles = 0)) }
                BLFpsChip("Меньше", config.particles == 1) { update(config.copy(particles = 1)) }
                BLFpsChip("Минимум", config.particles == 2) { update(config.copy(particles = 2)) }
            }
        }

        Column(Modifier.fillMaxWidth().blFpsGlass(shape).padding(13.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
            Text("ГРАФИЧЕСКИЙ ДВИЖОК", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            Text("Выбор рендерера и графического API. Эти параметры больше не находятся в общих настройках.",
                color = BLFpsGlass.Secondary, fontSize = 10.sp, lineHeight = 14.sp)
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

        Column(Modifier.fillMaxWidth().blFpsGlass(shape).padding(13.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
            Text("ЭФФЕКТЫ И ДЕТАЛИ", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            BLToggleRow("Мягкое освещение", "Сглаженное освещение блоков.", config.smoothLighting) { update(config.copy(smoothLighting = it)) }
            BLThinDivider()
            BLToggleRow("Тени сущностей", "Тени мобов и других существ.", config.entityShadows) { update(config.copy(entityShadows = it)) }
            BLThinDivider()
            BLToggleRow("Вертикальная синхронизация", "Уменьшает разрывы изображения.", config.vsync) { update(config.copy(vsync = it)) }
            BLThinDivider()
            Text("MipMap: ${config.mipmapLevels}", color = Color.White, fontSize = 11.sp)
            Slider(config.mipmapLevels.toFloat(), { update(config.copy(mipmapLevels = it.roundToInt().coerceIn(0,4))) }, valueRange = 0f..4f, steps = 3, colors = blFpsSliderColors())
            BLThinDivider()
            Text("Дальность сущностей: ${config.entityDistancePercent}%", color = Color.White, fontSize = 11.sp)
            Slider(config.entityDistancePercent.toFloat(), { update(config.copy(entityDistancePercent = it.roundToInt().coerceIn(50,200))) }, valueRange = 50f..200f, steps = 29, colors = blFpsSliderColors())
            BLThinDivider()
            Text("Смешивание биомов: ${config.biomeBlendRadius}", color = Color.White, fontSize = 11.sp)
            Slider(config.biomeBlendRadius.toFloat(), { update(config.copy(biomeBlendRadius = it.roundToInt().coerceIn(0,7))) }, valueRange = 0f..7f, steps = 6, colors = blFpsSliderColors())
        }

        Column(Modifier.fillMaxWidth().blFpsGlass(shape).padding(13.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
            Text("ПАМЯТЬ И СИСТЕМА", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            Text("Память Minecraft: ${settings.ramMb} МБ", color = Color.White, fontSize = 11.sp)
            Slider(settings.ramMb.toFloat().coerceIn(512f,maxRam.toFloat()),
                { updateSystem(settings.copy(ramMb = it.roundToInt().coerceIn(512,maxRam))) }, valueRange = 512f..maxRam.toFloat(), colors = blFpsSliderColors())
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
            color = BLFpsGlass.Secondary.copy(alpha = 0.72f), fontSize = 10.sp, lineHeight = 14.sp)
    }
    }
}

@Composable
private fun BLFpsChip(label: String, selected: Boolean, onClick: () -> Unit) {
    val shape = RoundedCornerShape(10.dp)
    Box(
        Modifier.clip(shape)
            .background(if (selected) BLFpsGlass.Button else BLFpsGlass.Nested, shape)
            .border(
                1.dp,
                if (selected) BLFpsGlass.Button else BLFpsGlass.Border.copy(alpha = 0.28f),
                shape
            )
            .clickable(onClick = onClick)
            .padding(horizontal = 12.dp, vertical = 9.dp)
    ) {
        Text(
            label,
            color = if (selected) BLFpsGlass.ButtonText else BLFpsGlass.Primary,
            fontSize = 10.sp,
            fontWeight = FontWeight.Bold,
            maxLines = 1
        )
    }
}

@Composable
internal fun BLToggleRow(title: String, description: String, checked: Boolean, onCheckedChange: (Boolean) -> Unit) {
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f).padding(end = 10.dp), verticalArrangement = Arrangement.spacedBy(3.dp)) {
            Text(title, color = Color.White, fontWeight = FontWeight.SemiBold, fontSize = 13.sp)
            Text(description, color = BLFpsGlass.Secondary, fontSize = 10.sp, lineHeight = 14.sp)
        }
        Switch(
            checked = checked,
            onCheckedChange = onCheckedChange,
            colors = SwitchDefaults.colors(
                checkedThumbColor = BLFpsGlass.ButtonText,
                checkedTrackColor = BLFpsGlass.Button,
                checkedBorderColor = BLFpsGlass.Button,
                uncheckedThumbColor = BLFpsGlass.Secondary,
                uncheckedTrackColor = BLFpsGlass.Nested,
                uncheckedBorderColor = BLFpsGlass.Border.copy(alpha = 0.30f)
            )
        )
    }
}

@Composable
internal fun BLBackAction(onClick: () -> Unit) {
    val shape = RoundedCornerShape(10.dp)
    Box(
        Modifier.clip(shape)
            .background(BLFpsGlass.Button, shape)
            .border(1.dp, BLFpsGlass.Border.copy(alpha = 0.4f), shape)
            .clickable(onClick = onClick)
            .padding(horizontal = 15.dp, vertical = 9.dp)
    ) {
        Text("Назад", color = BLFpsGlass.ButtonText, fontSize = 11.sp, fontWeight = FontWeight.Bold)
    }
}

@Composable
internal fun BLThinDivider() {
    Box(Modifier.fillMaxWidth().height(1.dp).background(Color.White.copy(alpha = 0.10f)))
}
