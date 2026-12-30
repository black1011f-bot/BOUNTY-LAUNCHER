package com.israadev.nuxlauncher.ui.screens

import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Add
import androidx.compose.material.icons.outlined.ArrowBack
import androidx.compose.material.icons.outlined.CheckCircle
import androidx.compose.material.icons.outlined.DeleteOutline
import androidx.compose.material.icons.outlined.Download
import androidx.compose.material.icons.outlined.Edit
import androidx.compose.material.icons.outlined.PlayArrow
import androidx.compose.material.icons.outlined.Search
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.core.models.Instance
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlin.math.PI
import kotlin.math.max
import kotlin.math.sin
import kotlin.random.Random

private val BLVBgPanel = Color.White.copy(alpha = 0.10f)
private val BLVCard = Color.White.copy(alpha = 0.11f)
private val BLVCardActive = Color.White.copy(alpha = 0.18f)
private val BLVBorder = Color.White.copy(alpha = 0.34f)
private val BLVText = Color.White
private val BLVMuted = Color.White.copy(alpha = 0.74f)
private val BLVSoft = Color.White.copy(alpha = 0.88f)
private val BLVAccent = Color.White.copy(alpha = 0.20f)
private val BLVDark = Color(0xFF263440)

private enum class BLVCategory(val label: String) {
    ALL("Все"),
    RELEASE("Release"),
    SNAPSHOT("Snapshot"),
    BETA("Beta"),
    ALPHA("Alpha")
}

private enum class BLVInstallFilter(val label: String) {
    ALL("Все сборки"),
    INSTALLED("Установлены"),
    PENDING("Не установлены")
}

private fun blvCategory(version: String): BLVCategory {
    val value = version.trim().lowercase()
    return when {
        Regex("""\d{2}w\d{2}[a-z]""").containsMatchIn(value) ||
            value.contains("snapshot") -> BLVCategory.SNAPSHOT
        value.startsWith("a") ||
            Regex("""(^|[.-])alpha([.-]|\d|$)""").containsMatchIn(value) -> BLVCategory.ALPHA
        value.startsWith("b") ||
            Regex("""(^|[.-])beta([.-]|\d|$)""").containsMatchIn(value) -> BLVCategory.BETA
        else -> BLVCategory.RELEASE
    }
}

@Composable
fun BLVersionsPage(
    instances: List<Instance>,
    selectedId: String?,
    onSelect: (Instance) -> Unit,
    onCreate: () -> Unit,
    onEdit: (Instance) -> Unit,
    onPlay: (Instance) -> Unit,
    onDelete: (Instance) -> Unit,
    onNavigateBack: () -> Unit = {},
    modifier: Modifier = Modifier
) {
    var search by remember { mutableStateOf("") }
    var category by remember { mutableStateOf(BLVCategory.ALL) }
    var installFilter by remember { mutableStateOf(BLVInstallFilter.ALL) }

    val selected = instances.firstOrNull { it.id == selectedId }
    val categoryCounts = remember(instances) {
        BLVCategory.values().associateWith { wanted ->
            if (wanted == BLVCategory.ALL) instances.size
            else instances.count { blvCategory(it.mcVersion) == wanted }
        }
    }
    val installedCount = instances.count { it.isDownloaded }
    val pendingCount = instances.size - installedCount

    val filtered = remember(instances, search, category, installFilter, selectedId) {
        instances.filter { item ->
            val matchesSearch = search.isBlank() ||
                item.name.contains(search, ignoreCase = true) ||
                item.mcVersion.contains(search, ignoreCase = true) ||
                item.loader.contains(search, ignoreCase = true)
            val matchesCategory = category == BLVCategory.ALL ||
                blvCategory(item.mcVersion) == category
            val matchesInstall = when (installFilter) {
                BLVInstallFilter.ALL -> true
                BLVInstallFilter.INSTALLED -> item.isDownloaded
                BLVInstallFilter.PENDING -> !item.isDownloaded
            }
            matchesSearch && matchesCategory && matchesInstall
        }.sortedWith(
            compareByDescending<Instance> { it.id == selectedId }
                .thenByDescending { it.isDownloaded }
                .thenBy { it.name.lowercase() }
        )
    }

    Box(modifier = modifier.fillMaxSize()) {
        // The dashboard draws the user's secondary wallpaper behind this screen.
        // Leave the canvas clear so the same blurred image remains visible through glass.
        Column(
            modifier = Modifier.fillMaxSize()
                .padding(start = 15.dp, end = 15.dp, top = 13.dp, bottom = 8.dp),
            verticalArrangement = Arrangement.spacedBy(9.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Surface(
                    modifier = Modifier.size(42.dp).clickable(onClick = onNavigateBack)
                        .blHomeGlass(RoundedCornerShape(12.dp)),
                    color = Color.Transparent,
                    shape = RoundedCornerShape(12.dp),
                    border = androidx.compose.foundation.BorderStroke(1.dp, BLVBorder)
                ) {
                    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                        Icon(Icons.Outlined.ArrowBack, contentDescription = "Назад", tint = Color.White, modifier = Modifier.size(18.dp))
                    }
                }
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Text(
                        "BOUNTY LAUNCHER  /  MINECRAFT JAVA",
                        color = BLVMuted,
                        fontSize = 9.sp,
                        fontWeight = FontWeight.Bold,
                        letterSpacing = 1.1.sp
                    )
                    Text(
                        "Версии",
                        color = BLVText,
                        fontSize = 27.sp,
                        lineHeight = 30.sp,
                        fontWeight = FontWeight.ExtraBold
                    )
                }
                Surface(
                    color = Color.Transparent,
                    shape = RoundedCornerShape(12.dp),
                    border = androidx.compose.foundation.BorderStroke(1.dp, BLVBorder),
                    modifier = Modifier.height(42.dp).clickable(onClick = onCreate)
                        .blHomeGlass(RoundedCornerShape(12.dp))
                ) {
                    Row(
                        Modifier.padding(horizontal = 12.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(6.dp)
                    ) {
                        Icon(Icons.Outlined.Add, contentDescription = null, tint = BLVText, modifier = Modifier.size(17.dp))
                        Text("НОВАЯ", color = BLVText, fontSize = 9.sp, fontWeight = FontWeight.ExtraBold)
                    }
                }
            }

            if (selected != null) {
                BLVSelectedVersionCard(
                    instance = selected,
                    onPlay = { onPlay(selected) }
                )
            } else {
                Surface(
                    modifier = Modifier.fillMaxWidth().blHomeGlass(RoundedCornerShape(15.dp)),
                    color = Color.Transparent,
                    shape = RoundedCornerShape(15.dp),
                    border = androidx.compose.foundation.BorderStroke(1.dp, BLVBorder)
                ) {
                    Row(
                        Modifier.fillMaxWidth().padding(horizontal = 13.dp, vertical = 10.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                            Text("ТВОЯ БИБЛИОТЕКА", color = BLVText, fontSize = 10.sp, fontWeight = FontWeight.ExtraBold)
                            Text("Создай или выбери сборку для запуска.", color = BLVMuted, fontSize = 10.sp)
                        }
                        Text("${instances.size} СБ.", color = BLVSoft, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                    }
                }
            }

            BLVSearchField(
                value = search,
                onValueChange = { search = it },
                placeholder = "Поиск по названию, версии или загрузчику"
            )

            Row(
                modifier = Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(7.dp)
            ) {
                BLVCategory.values().forEach { item ->
                    BLVFilterChip(
                        label = item.label,
                        count = categoryCounts[item] ?: 0,
                        selected = category == item,
                        onClick = { category = item }
                    )
                }
            }

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(7.dp)
            ) {
                BLVInstallFilter.values().forEach { item ->
                    val count = when (item) {
                        BLVInstallFilter.ALL -> instances.size
                        BLVInstallFilter.INSTALLED -> installedCount
                        BLVInstallFilter.PENDING -> pendingCount
                    }
                    BLVInstallChip(
                        label = item.label,
                        count = count,
                        selected = installFilter == item,
                        modifier = Modifier.weight(1f),
                        onClick = { installFilter = item }
                    )
                }
            }

            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    if (category == BLVCategory.ALL) "МОИ СБОРКИ" else category.label.uppercase() + "  /  МОИ СБОРКИ",
                    color = BLVMuted,
                    fontSize = 9.sp,
                    fontWeight = FontWeight.ExtraBold,
                    letterSpacing = 0.9.sp,
                    modifier = Modifier.weight(1f)
                )
                Text("${filtered.size} НАЙДЕНО", color = BLVSoft, fontSize = 9.sp, fontWeight = FontWeight.Bold)
            }

            when {
                instances.isEmpty() -> BLVEmptyPanel(
                    title = "Библиотека пока пуста",
                    message = "Создай первую сборку Minecraft Java. Она появится здесь.",
                    action = "СОЗДАТЬ СБОРКУ",
                    onAction = onCreate,
                    modifier = Modifier.weight(1f)
                )
                filtered.isEmpty() -> BLVEmptyPanel(
                    title = "Ничего не найдено",
                    message = "Измени категорию, фильтр или поисковый запрос.",
                    action = "СБРОСИТЬ ФИЛЬТРЫ",
                    onAction = {
                        search = ""
                        category = BLVCategory.ALL
                        installFilter = BLVInstallFilter.ALL
                    },
                    modifier = Modifier.weight(1f)
                )
                else -> LazyColumn(
                    modifier = Modifier.weight(1f).fillMaxWidth(),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                    contentPadding = PaddingValues(bottom = 14.dp)
                ) {
                    items(filtered, key = { it.id }) { instance ->
                        BLVVersionCard(
                            instance = instance,
                            selected = instance.id == selectedId,
                            onSelect = { onSelect(instance) },
                            onEdit = { onEdit(instance) },
                            onPlay = { onPlay(instance) },
                            onDelete = { onDelete(instance) }
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun BLVSelectedVersionCard(instance: Instance, onPlay: () -> Unit) {
    Surface(
        modifier = Modifier.fillMaxWidth().blHomeGlass(RoundedCornerShape(15.dp), selected = true),
        color = Color.Transparent,
        shape = RoundedCornerShape(15.dp),
        border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xBFD5E0EA))
    ) {
        Row(
            Modifier.fillMaxWidth().padding(horizontal = 13.dp, vertical = 10.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Surface(
                color = Color.Transparent,
                shape = RoundedCornerShape(10.dp),
                modifier = Modifier.size(42.dp).blHomeGlass(RoundedCornerShape(10.dp))
            ) {
                Box(contentAlignment = Alignment.Center) {
                    Text("MC", color = Color.White, fontSize = 12.sp, fontWeight = FontWeight.Black)
                }
            }
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text("АКТИВНАЯ СБОРКА", color = BLVMuted, fontSize = 8.sp, fontWeight = FontWeight.ExtraBold, letterSpacing = 0.75.sp)
                Text(instance.name, color = BLVText, fontSize = 13.sp, fontWeight = FontWeight.Bold, maxLines = 1)
                Text("Minecraft ${instance.mcVersion}  ·  ${instance.loader}", color = BLVMuted, fontSize = 9.sp, maxLines = 1)
            }
            Button(
                onClick = onPlay,
                modifier = Modifier.height(36.dp).blHomeGlass(RoundedCornerShape(9.dp)),
                shape = RoundedCornerShape(9.dp),
                colors = ButtonDefaults.buttonColors(containerColor = Color.Transparent, contentColor = Color.White),
                contentPadding = PaddingValues(horizontal = 10.dp, vertical = 5.dp)
            ) {
                Icon(
                    if (instance.isDownloaded) Icons.Outlined.PlayArrow else Icons.Outlined.Download,
                    contentDescription = null,
                    modifier = Modifier.size(15.dp)
                )
                Spacer(Modifier.width(4.dp))
                Text(if (instance.isDownloaded) "ИГРАТЬ" else "УСТАНОВИТЬ", fontSize = 8.sp, fontWeight = FontWeight.ExtraBold)
            }
        }
    }
}

@Composable
private fun BLVSearchField(value: String, onValueChange: (String) -> Unit, placeholder: String) {
    Surface(
        modifier = Modifier.fillMaxWidth().blHomeGlass(RoundedCornerShape(12.dp)),
        color = Color.Transparent,
        shape = RoundedCornerShape(12.dp),
        border = androidx.compose.foundation.BorderStroke(1.dp, BLVBorder)
    ) {
        Row(Modifier.padding(horizontal = 12.dp, vertical = 11.dp), verticalAlignment = Alignment.CenterVertically) {
            Icon(Icons.Outlined.Search, contentDescription = null, tint = BLVMuted, modifier = Modifier.size(17.dp))
            Spacer(Modifier.width(9.dp))
            Box(Modifier.weight(1f)) {
                if (value.isEmpty()) Text(placeholder, color = BLVMuted, fontSize = 11.sp, maxLines = 1)
                BasicTextField(
                    value = value,
                    onValueChange = onValueChange,
                    singleLine = true,
                    textStyle = TextStyle(color = BLVText, fontSize = 11.sp),
                    cursorBrush = androidx.compose.ui.graphics.SolidColor(BLVText),
                    modifier = Modifier.fillMaxWidth()
                )
            }
            if (value.isNotEmpty()) {
                Text(
                    "СБРОС",
                    color = BLVSoft,
                    fontSize = 8.sp,
                    fontWeight = FontWeight.ExtraBold,
                    modifier = Modifier.clip(RoundedCornerShape(5.dp)).clickable { onValueChange("") }
                        .padding(start = 8.dp, top = 5.dp, bottom = 5.dp)
                )
            }
        }
    }
}

@Composable
private fun BLVFilterChip(label: String, count: Int, selected: Boolean, onClick: () -> Unit) {
    val chipShape = RoundedCornerShape(9.dp)
    Surface(
        modifier = Modifier.height(34.dp).clickable(onClick = onClick)
            .blHomeGlass(chipShape, selected = selected),
        color = Color.Transparent,
        shape = chipShape,
        border = androidx.compose.foundation.BorderStroke(1.dp, Color.Transparent)
    ) {
        Row(
            Modifier.padding(horizontal = 11.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            Text(label, color = Color.White, fontSize = 9.sp, fontWeight = if (selected) FontWeight.ExtraBold else FontWeight.Medium)
            Text(count.toString(), color = Color.White.copy(alpha = 0.82f), fontSize = 8.sp, fontWeight = FontWeight.Bold)
        }
    }
}

@Composable
private fun BLVInstallChip(
    label: String,
    count: Int,
    selected: Boolean,
    modifier: Modifier = Modifier,
    onClick: () -> Unit
) {
    Surface(
        modifier = modifier.height(32.dp).clickable(onClick = onClick)
            .blHomeGlass(RoundedCornerShape(8.dp), selected = selected),
        color = Color.Transparent,
        shape = RoundedCornerShape(8.dp),
        border = androidx.compose.foundation.BorderStroke(1.dp, Color.Transparent)
    ) {
        Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
            Text(
                "$label  $count",
                color = Color.White.copy(alpha = if (selected) 1f else 0.78f),
                fontSize = 8.sp,
                fontWeight = if (selected) FontWeight.ExtraBold else FontWeight.Medium,
                maxLines = 1
            )
        }
    }
}

@Composable
private fun BLVVersionCard(
    instance: Instance,
    selected: Boolean,
    onSelect: () -> Unit,
    onEdit: () -> Unit,
    onPlay: () -> Unit,
    onDelete: () -> Unit
) {
    val category = blvCategory(instance.mcVersion)
    val statusText = if (instance.isDownloaded) "УСТАНОВЛЕНА" else "ОЖИДАЕТ УСТАНОВКИ"
    val cardShape = RoundedCornerShape(14.dp)
    Surface(
        modifier = Modifier.fillMaxWidth().clickable(onClick = onSelect)
            .blHomeGlass(cardShape, selected = selected),
        color = Color.Transparent,
        shape = cardShape,
        border = androidx.compose.foundation.BorderStroke(
            if (selected) 1.3.dp else 1.dp,
            if (selected) Color(0xFFC9D4DF) else BLVBorder
        )
    ) {
        Column(
            Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 10.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    "MC  ${instance.mcVersion}",
                    color = BLVText,
                    fontSize = 10.sp,
                    fontWeight = FontWeight.ExtraBold,
                    modifier = Modifier.blHomeGlass(RoundedCornerShape(6.dp))
                        .padding(horizontal = 8.dp, vertical = 5.dp)
                )
                Spacer(Modifier.width(7.dp))
                Text(category.label.uppercase(), color = BLVMuted, fontSize = 8.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.65.sp)
                Spacer(Modifier.weight(1f))
                if (selected) {
                    Icon(Icons.Outlined.CheckCircle, contentDescription = null, tint = BLVText, modifier = Modifier.size(14.dp))
                    Spacer(Modifier.width(4.dp))
                    Text("ВЫБРАНА", color = BLVText, fontSize = 8.sp, fontWeight = FontWeight.ExtraBold)
                } else {
                    Text(statusText, color = BLVMuted, fontSize = 8.sp, fontWeight = FontWeight.Bold)
                }
            }
            Text(instance.name, color = BLVText, fontSize = 15.sp, lineHeight = 18.sp, fontWeight = FontWeight.Bold, maxLines = 2)
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(instance.loader.uppercase(), color = BLVSoft, fontSize = 8.sp, fontWeight = FontWeight.ExtraBold, letterSpacing = 0.45.sp)
                Spacer(Modifier.width(7.dp))
                Box(Modifier.width(3.dp).height(3.dp).background(BLVMuted, RoundedCornerShape(50)))
                Spacer(Modifier.width(7.dp))
                Text("Minecraft Java Edition", color = BLVMuted, fontSize = 9.sp)
            }
            Box(Modifier.fillMaxWidth().height(1.dp).background(Color.White.copy(alpha = 0.25f)))
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                OutlinedButton(
                    onClick = onEdit,
                    modifier = Modifier.weight(1f).height(35.dp).blHomeGlass(RoundedCornerShape(8.dp)),
                    shape = RoundedCornerShape(8.dp),
                    border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.30f)),
                    colors = ButtonDefaults.outlinedButtonColors(containerColor = Color.Transparent, contentColor = Color.White),
                    contentPadding = PaddingValues(horizontal = 5.dp, vertical = 4.dp)
                ) {
                    Icon(Icons.Outlined.Edit, contentDescription = null, modifier = Modifier.size(13.dp))
                    Spacer(Modifier.width(3.dp))
                    Text("ИЗМЕНИТЬ", fontSize = 8.sp, fontWeight = FontWeight.Bold)
                }
                OutlinedButton(
                    onClick = onDelete,
                    modifier = Modifier.height(35.dp).blHomeGlass(RoundedCornerShape(8.dp)),
                    shape = RoundedCornerShape(8.dp),
                    border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.30f)),
                    colors = ButtonDefaults.outlinedButtonColors(containerColor = Color.Transparent, contentColor = Color.White),
                    contentPadding = PaddingValues(horizontal = 9.dp, vertical = 4.dp)
                ) {
                    Icon(Icons.Outlined.DeleteOutline, contentDescription = null, modifier = Modifier.size(14.dp))
                }
                Button(
                    onClick = onPlay,
                    modifier = Modifier.weight(1.15f).height(35.dp).blHomeGlass(RoundedCornerShape(8.dp)),
                    shape = RoundedCornerShape(8.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = Color.Transparent, contentColor = Color.White),
                    contentPadding = PaddingValues(horizontal = 7.dp, vertical = 4.dp)
                ) {
                    Icon(
                        if (instance.isDownloaded) Icons.Outlined.PlayArrow else Icons.Outlined.Download,
                        contentDescription = null,
                        modifier = Modifier.size(14.dp)
                    )
                    Spacer(Modifier.width(3.dp))
                    Text(if (instance.isDownloaded) "ЗАПУСТИТЬ" else "УСТАНОВИТЬ", fontSize = 8.sp, fontWeight = FontWeight.ExtraBold)
                }
            }
        }
    }
}

@Composable
private fun BLVEmptyPanel(
    title: String,
    message: String,
    action: String,
    onAction: () -> Unit,
    modifier: Modifier = Modifier
) {
    Surface(
        modifier = modifier.fillMaxWidth().blHomeGlass(RoundedCornerShape(16.dp)),
        color = Color.Transparent,
        shape = RoundedCornerShape(16.dp),
        border = androidx.compose.foundation.BorderStroke(1.dp, BLVBorder)
    ) {
        Column(
            Modifier.fillMaxSize().padding(20.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center
        ) {
            Surface(
                color = Color.Transparent,
                shape = RoundedCornerShape(13.dp),
                modifier = Modifier.blHomeGlass(RoundedCornerShape(13.dp))
            ) {
                Icon(Icons.Outlined.Add, contentDescription = null, tint = Color.White, modifier = Modifier.padding(12.dp).size(22.dp))
            }
            Spacer(Modifier.height(12.dp))
            Text(title, color = BLVText, fontSize = 15.sp, fontWeight = FontWeight.Bold)
            Spacer(Modifier.height(5.dp))
            Text(message, color = BLVMuted, fontSize = 10.sp, lineHeight = 15.sp)
            Spacer(Modifier.height(12.dp))
            OutlinedButton(
                onClick = onAction,
                shape = RoundedCornerShape(9.dp),
                border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.34f)),
                modifier = Modifier.blHomeGlass(RoundedCornerShape(9.dp)),
                colors = ButtonDefaults.outlinedButtonColors(containerColor = Color.Transparent, contentColor = Color.White)
            ) {
                Text(action, fontSize = 9.sp, fontWeight = FontWeight.ExtraBold)
            }
        }
    }
}

private data class BLSnowflake(val x: Float, val y: Float, val radius: Float, val speed: Float, val phase: Float)

@Composable
internal fun BLWinterVersionsBackground(modifier: Modifier = Modifier) {
    var leftLamp by remember { mutableStateOf(true) }
    var rightLamp by remember { mutableStateOf(true) }

    LaunchedEffect(Unit) {
        while (isActive) {
            delay(Random.nextLong(2_100L, 4_900L))
            leftLamp = false
            delay(Random.nextLong(70L, 150L))
            leftLamp = true
            if (Random.nextFloat() > 0.45f) {
                delay(Random.nextLong(90L, 210L))
                leftLamp = false
                delay(65L)
                leftLamp = true
            }
        }
    }
    LaunchedEffect(Unit) {
        delay(Random.nextLong(700L, 1_800L))
        while (isActive) {
            delay(Random.nextLong(2_800L, 5_300L))
            rightLamp = false
            delay(Random.nextLong(55L, 125L))
            rightLamp = true
            if (Random.nextFloat() > 0.55f) {
                delay(Random.nextLong(75L, 180L))
                rightLamp = false
                delay(80L)
                rightLamp = true
            }
        }
    }

    val leftGlow by animateFloatAsState(if (leftLamp) 1f else 0.10f, animationSpec = tween(130))
    val rightGlow by animateFloatAsState(if (rightLamp) 1f else 0.10f, animationSpec = tween(130))
    val transition = rememberInfiniteTransition()
    val snowPhase by transition.animateFloat(
        initialValue = 0f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(animation = tween(12_000), repeatMode = RepeatMode.Restart)
    )
    val snowflakes = remember {
        List(76) {
            BLSnowflake(
                x = Random.nextFloat(),
                y = Random.nextFloat(),
                radius = Random.nextFloat() * 1.7f + 0.65f,
                speed = Random.nextFloat() * 0.55f + 0.35f,
                phase = Random.nextFloat()
            )
        }
    }

    Canvas(modifier = modifier) {
        drawRect(brush = Brush.verticalGradient(listOf(Color(0xFF0A1420), Color(0xFF172331), Color(0xFF111A24), Color(0xFF070C12))))

        val skylineX = listOf(0.00f, 0.09f, 0.19f, 0.79f, 0.90f)
        skylineX.forEachIndexed { index, x ->
            val buildingW = size.width * if (index == 0 || index == 4) 0.13f else 0.10f
            val top = size.height * (0.32f + (index % 3) * 0.045f)
            drawRoundRect(
                color = Color(0xFF101B27),
                topLeft = Offset(size.width * x, top),
                size = Size(buildingW, size.height * 0.43f),
                cornerRadius = CornerRadius(5f, 5f)
            )
            for (row in 0..4) {
                for (col in 0..1) {
                    val wx = size.width * x + 7f + col * (buildingW * 0.48f)
                    val wy = top + 13f + row * 22f
                    drawRect(
                        color = Color(0xFFB9C9D8).copy(alpha = if ((row + col + index) % 3 == 0) 0.17f else 0.06f),
                        topLeft = Offset(wx, wy),
                        size = Size(3.2f, 5.2f)
                    )
                }
            }
        }

        drawRect(
            brush = Brush.verticalGradient(
                colors = listOf(Color(0x001B2937), Color(0xB7D6E0E8), Color(0xFFCBD6DF)),
                startY = size.height * 0.73f,
                endY = size.height
            ),
            topLeft = Offset(0f, size.height * 0.70f),
            size = Size(size.width, size.height * 0.30f)
        )
        drawWinterPine(size.width * 0.10f, size.height * 0.70f, size.height * 0.27f)
        drawWinterPine(size.width * 0.91f, size.height * 0.69f, size.height * 0.30f)
        drawWinterPine(size.width * 0.03f, size.height * 0.75f, size.height * 0.19f)
        drawWinterPine(size.width * 0.97f, size.height * 0.76f, size.height * 0.20f)

        val carTop = size.height * 0.615f
        val carBottom = size.height * 0.915f
        val carLeft = size.width * 0.145f
        val carRight = size.width * 0.855f
        val carWidth = carRight - carLeft
        val body = Path().apply {
            moveTo(carLeft + carWidth * 0.18f, carTop + size.height * 0.06f)
            lineTo(carLeft + carWidth * 0.82f, carTop + size.height * 0.06f)
            lineTo(carRight, carBottom - size.height * 0.07f)
            lineTo(carRight - carWidth * 0.06f, carBottom)
            lineTo(carLeft + carWidth * 0.06f, carBottom)
            lineTo(carLeft, carBottom - size.height * 0.07f)
            close()
        }
        drawPath(body, Color(0xFF202B36))
        drawPath(body, Color(0xFF83919D).copy(alpha = 0.45f), style = androidx.compose.ui.graphics.drawscope.Stroke(width = 1.5f))

        val glass = Path().apply {
            moveTo(carLeft + carWidth * 0.25f, carTop + size.height * 0.055f)
            lineTo(carRight - carWidth * 0.25f, carTop + size.height * 0.055f)
            lineTo(carRight - carWidth * 0.32f, carTop + size.height * 0.145f)
            lineTo(carLeft + carWidth * 0.32f, carTop + size.height * 0.145f)
            close()
        }
        drawPath(glass, Color(0xFF101B27))
        drawLine(
            Color(0xFF8F9DA8).copy(alpha = 0.48f),
            Offset(size.width * 0.5f, carTop + size.height * 0.06f),
            Offset(size.width * 0.5f, carTop + size.height * 0.145f),
            strokeWidth = 1.5f
        )
        drawRoundRect(
            color = Color(0xFF17212B),
            topLeft = Offset(carLeft + carWidth * 0.17f, carTop + size.height * 0.15f),
            size = Size(carWidth * 0.66f, size.height * 0.075f),
            cornerRadius = CornerRadius(9f, 9f)
        )
        drawRoundRect(
            color = Color(0xFF070B10),
            topLeft = Offset(size.width * 0.425f, carTop + size.height * 0.19f),
            size = Size(size.width * 0.15f, size.height * 0.07f),
            cornerRadius = CornerRadius(5f, 5f)
        )
        drawRoundRect(
            color = Color(0xFF63717D),
            topLeft = Offset(carLeft + carWidth * 0.07f, carBottom - size.height * 0.035f),
            size = Size(carWidth * 0.86f, size.height * 0.025f),
            cornerRadius = CornerRadius(6f, 6f)
        )

        val lampY = carTop + size.height * 0.145f
        val leftCenter = Offset(carLeft + carWidth * 0.17f, lampY)
        val rightCenter = Offset(carRight - carWidth * 0.17f, lampY)
        val lampRadius = size.width * 0.22f
        drawCircle(
            Brush.radialGradient(
                listOf(Color(0xFFFFF1C5).copy(alpha = 0.34f * leftGlow), Color(0xFFFFD98A).copy(alpha = 0.12f * leftGlow), Color.Transparent),
                center = leftCenter, radius = lampRadius
            ),
            radius = lampRadius, center = leftCenter
        )
        drawCircle(
            Brush.radialGradient(
                listOf(Color(0xFFFFF1C5).copy(alpha = 0.34f * rightGlow), Color(0xFFFFD98A).copy(alpha = 0.12f * rightGlow), Color.Transparent),
                center = rightCenter, radius = lampRadius
            ),
            radius = lampRadius, center = rightCenter
        )
        drawRoundRect(
            color = Color(0xFFFFEBC0).copy(alpha = 0.25f + 0.75f * leftGlow),
            topLeft = Offset(leftCenter.x - size.width * 0.047f, leftCenter.y - size.height * 0.012f),
            size = Size(size.width * 0.094f, size.height * 0.027f),
            cornerRadius = CornerRadius(8f, 8f)
        )
        drawRoundRect(
            color = Color(0xFFFFEBC0).copy(alpha = 0.25f + 0.75f * rightGlow),
            topLeft = Offset(rightCenter.x - size.width * 0.047f, rightCenter.y - size.height * 0.012f),
            size = Size(size.width * 0.094f, size.height * 0.027f),
            cornerRadius = CornerRadius(8f, 8f)
        )

        snowflakes.forEach { flake ->
            val progress = (snowPhase * flake.speed + flake.phase) % 1f
            val y = (flake.y + progress * 0.40f) % 1f
            val x = flake.x + sin((progress + flake.phase) * (2f * PI).toFloat()) * 0.012f
            val alpha = 0.28f + (flake.radius / 2.4f) * 0.40f
            drawCircle(
                color = Color(0xFFEAF2F8).copy(alpha = alpha.coerceIn(0.2f, 0.68f)),
                radius = flake.radius,
                center = Offset(size.width * x, size.height * y)
            )
        }
    }
}

private fun DrawScope.drawWinterPine(centerX: Float, baseY: Float, height: Float) {
    val trunkWidth = max(3f, height * 0.045f)
    drawRect(
        color = Color(0xFF17232D),
        topLeft = Offset(centerX - trunkWidth * 0.5f, baseY - height * 0.14f),
        size = Size(trunkWidth, height * 0.14f)
    )
    for (layer in 0..2) {
        val layerTop = baseY - height * (0.94f - layer * 0.27f)
        val layerBottom = baseY - height * (0.45f - layer * 0.18f)
        val halfWidth = height * (0.17f + layer * 0.07f)
        val tree = Path().apply {
            moveTo(centerX, layerTop)
            lineTo(centerX - halfWidth, layerBottom)
            lineTo(centerX + halfWidth, layerBottom)
            close()
        }
        drawPath(tree, Color(0xFF172733))
        drawLine(
            Color(0xFFB7C7D3).copy(alpha = 0.36f),
            Offset(centerX, layerTop + height * 0.025f),
            Offset(centerX - halfWidth * 0.53f, layerBottom - height * 0.018f),
            strokeWidth = max(1f, height * 0.012f)
        )
    }
}
