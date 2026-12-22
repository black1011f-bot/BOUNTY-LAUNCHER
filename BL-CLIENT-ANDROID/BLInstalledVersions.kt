package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Add
import androidx.compose.material.icons.outlined.CheckCircle
import androidx.compose.material.icons.outlined.Edit
import androidx.compose.material.icons.outlined.Search
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import com.israadev.nuxlauncher.core.models.Instance

private val BLVersionBg = Color(0xFF080A0D)
private val BLVersionPanel = Color(0xFF12161B)
private val BLVersionCard = Color(0xFF171C22)
private val BLVersionSelected = Color(0xFF20262E)
private val BLVersionLine = Color(0xFF303943)
private val BLVersionText = Color(0xFFF3F5F7)
private val BLVersionMuted = Color(0xFF9AA4AF)
private val BLVersionSoft = Color(0xFFD8DDE3)
private val BLVersionButton = Color(0xFFE9EDF1)

private enum class BLVersionFilter { ALL, INSTALLED, PENDING }

@Composable
fun BLVersionsPage(
    instances: List<Instance>,
    selectedId: String?,
    onSelect: (Instance) -> Unit,
    onCreate: () -> Unit,
    onEdit: (Instance) -> Unit,
    onPlay: (Instance) -> Unit,
    onDelete: (Instance) -> Unit,
    modifier: Modifier = Modifier
) {
    var searchQuery by remember { mutableStateOf("") }
    var filter by remember { mutableStateOf(BLVersionFilter.ALL) }

    val installedCount = instances.count { it.isDownloaded }
    val pendingCount = instances.size - installedCount
    val filteredInstances = remember(instances, searchQuery, filter, selectedId) {
        instances
            .filter { instance ->
                val matchesSearch = searchQuery.isBlank() ||
                    instance.name.contains(searchQuery, ignoreCase = true) ||
                    instance.mcVersion.contains(searchQuery, ignoreCase = true) ||
                    instance.loader.contains(searchQuery, ignoreCase = true)
                val matchesFilter = when (filter) {
                    BLVersionFilter.ALL -> true
                    BLVersionFilter.INSTALLED -> instance.isDownloaded
                    BLVersionFilter.PENDING -> !instance.isDownloaded
                }
                matchesSearch && matchesFilter
            }
            .sortedWith(
                compareByDescending<Instance> { it.id == selectedId }
                    .thenByDescending { it.isDownloaded }
                    .thenBy { it.name.lowercase() }
            )
    }

    Column(
        modifier = modifier.fillMaxSize()
            .background(BLVersionBg)
            .padding(start = 16.dp, end = 16.dp, top = 18.dp, bottom = 10.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    "БИБЛИОТЕКА  /  MINECRAFT JAVA",
                    color = BLVersionMuted,
                    fontSize = 9.sp,
                    fontWeight = FontWeight.Bold,
                    letterSpacing = 1.15.sp,
                    modifier = Modifier.weight(1f)
                )
                Surface(
                    color = BLVersionSelected,
                    shape = RoundedCornerShape(50),
                    border = BorderStroke(1.dp, BLVersionLine)
                ) {
                    Text(
                        "${instances.size} СБОРКИ",
                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 6.dp),
                        color = BLVersionSoft,
                        fontSize = 9.sp,
                        fontWeight = FontWeight.Bold,
                        letterSpacing = 0.4.sp
                    )
                }
            }

            Text(
                "Мои версии",
                color = BLVersionText,
                fontSize = 28.sp,
                lineHeight = 32.sp,
                fontWeight = FontWeight.ExtraBold
            )
            Text(
                "Управляй игровыми сборками и выбирай, какую запустить.",
                color = BLVersionMuted,
                fontSize = 12.sp,
                lineHeight = 17.sp
            )

            Button(
                onClick = onCreate,
                modifier = Modifier.fillMaxWidth().height(48.dp),
                shape = RoundedCornerShape(13.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = BLVersionButton,
                    contentColor = Color(0xFF101317)
                ),
                contentPadding = PaddingValues(horizontal = 14.dp, vertical = 9.dp)
            ) {
                Icon(Icons.Outlined.Add, contentDescription = null, modifier = Modifier.size(18.dp))
                Spacer(Modifier.width(8.dp))
                Text("СОЗДАТЬ НОВУЮ СБОРКУ", fontSize = 11.sp, fontWeight = FontWeight.ExtraBold)
            }
        }

        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
            BLVersionStat("ВСЕ", instances.size.toString(), Modifier.weight(1f))
            BLVersionStat("УСТАНОВЛЕНО", installedCount.toString(), Modifier.weight(1f))
            BLVersionStat("ОЖИДАЮТ", pendingCount.toString(), Modifier.weight(1f))
        }

        BLVersionSearchField(
            value = searchQuery,
            onValueChange = { searchQuery = it },
            placeholder = "Название, версия или загрузчик"
        )

        Row(horizontalArrangement = Arrangement.spacedBy(7.dp), modifier = Modifier.fillMaxWidth()) {
            BLVersionFilterChip(
                text = "Все",
                count = instances.size,
                selected = filter == BLVersionFilter.ALL,
                modifier = Modifier.weight(1f),
                onClick = { filter = BLVersionFilter.ALL }
            )
            BLVersionFilterChip(
                text = "Установлены",
                count = installedCount,
                selected = filter == BLVersionFilter.INSTALLED,
                modifier = Modifier.weight(1f),
                onClick = { filter = BLVersionFilter.INSTALLED }
            )
            BLVersionFilterChip(
                text = "Не установлены",
                count = pendingCount,
                selected = filter == BLVersionFilter.PENDING,
                modifier = Modifier.weight(1f),
                onClick = { filter = BLVersionFilter.PENDING }
            )
        }

        when {
            instances.isEmpty() -> BLVersionsEmptyState(
                title = "Здесь пока пусто",
                message = "Создай первую сборку Minecraft. Она появится в этом списке.",
                action = "Создать сборку",
                onAction = onCreate,
                modifier = Modifier.weight(1f)
            )
            filteredInstances.isEmpty() -> BLVersionsEmptyState(
                title = "Ничего не найдено",
                message = "Измени запрос или выбери другой фильтр.",
                action = "Сбросить фильтры",
                onAction = {
                    searchQuery = ""
                    filter = BLVersionFilter.ALL
                },
                modifier = Modifier.weight(1f)
            )
            else -> LazyColumn(
                modifier = Modifier.weight(1f),
                verticalArrangement = Arrangement.spacedBy(10.dp),
                contentPadding = PaddingValues(bottom = 18.dp)
            ) {
                items(filteredInstances, key = { it.id }) { instance ->
                    BLVersionCard(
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

@Composable
private fun BLVersionStat(label: String, value: String, modifier: Modifier = Modifier) {
    Surface(
        modifier = modifier,
        color = BLVersionPanel,
        shape = RoundedCornerShape(13.dp),
        border = BorderStroke(1.dp, BLVersionLine)
    ) {
        Column(
            modifier = Modifier.padding(horizontal = 10.dp, vertical = 11.dp),
            verticalArrangement = Arrangement.spacedBy(3.dp)
        ) {
            Text(value, color = BLVersionText, fontSize = 19.sp, fontWeight = FontWeight.Bold)
            Text(
                label,
                color = BLVersionMuted,
                fontSize = 8.sp,
                fontWeight = FontWeight.Bold,
                letterSpacing = 0.45.sp,
                maxLines = 1
            )
        }
    }
}

@Composable
private fun BLVersionSearchField(
    value: String,
    onValueChange: (String) -> Unit,
    placeholder: String
) {
    Surface(
        modifier = Modifier.fillMaxWidth(),
        color = BLVersionPanel,
        shape = RoundedCornerShape(13.dp),
        border = BorderStroke(1.dp, BLVersionLine)
    ) {
        Row(
            modifier = Modifier.padding(horizontal = 13.dp, vertical = 13.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Icon(
                Icons.Outlined.Search,
                contentDescription = null,
                tint = BLVersionMuted,
                modifier = Modifier.size(18.dp)
            )
            Spacer(Modifier.width(10.dp))
            Box(modifier = Modifier.weight(1f)) {
                if (value.isEmpty()) {
                    Text(placeholder, color = BLVersionMuted, fontSize = 12.sp)
                }
                BasicTextField(
                    value = value,
                    onValueChange = onValueChange,
                    singleLine = true,
                    textStyle = TextStyle(color = BLVersionText, fontSize = 12.sp),
                    cursorBrush = androidx.compose.ui.graphics.SolidColor(BLVersionText),
                    modifier = Modifier.fillMaxWidth()
                )
            }
            if (value.isNotEmpty()) {
                Text(
                    "СБРОС",
                    color = BLVersionSoft,
                    fontSize = 9.sp,
                    fontWeight = FontWeight.Bold,
                    modifier = Modifier.clip(RoundedCornerShape(7.dp))
                        .clickable { onValueChange("") }
                        .padding(start = 8.dp, top = 5.dp, bottom = 5.dp)
                )
            }
        }
    }
}

@Composable
private fun BLVersionFilterChip(
    text: String,
    count: Int,
    selected: Boolean,
    modifier: Modifier = Modifier,
    onClick: () -> Unit
) {
    Surface(
        modifier = modifier.height(38.dp).clickable(onClick = onClick),
        color = if (selected) BLVersionButton else BLVersionPanel,
        shape = RoundedCornerShape(10.dp),
        border = BorderStroke(1.dp, if (selected) BLVersionButton else BLVersionLine)
    ) {
        Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
            Text(
                "$text  $count",
                color = if (selected) Color(0xFF101317) else BLVersionMuted,
                fontSize = 9.sp,
                fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                maxLines = 1
            )
        }
    }
}

@Composable
private fun BLVersionCard(
    instance: Instance,
    selected: Boolean,
    onSelect: () -> Unit,
    onEdit: (() -> Unit)?,
    onPlay: (() -> Unit)? = null,
    onDelete: (() -> Unit)? = null,
    compact: Boolean = false
) {
    val loaderLabel = when {
        instance.loader.contains("fabric", true) -> "FABRIC"
        instance.loader.contains("forge", true) -> "FORGE"
        instance.loader.contains("quilt", true) -> "QUILT"
        instance.loader.contains("neoforge", true) -> "NEOFORGE"
        instance.loader.contains("vanilla", true) -> "VANILLA"
        else -> instance.loader.uppercase()
    }
    val legacyLoader = instance.loader.contains("rust", true) ||
        instance.loader.contains("starling", true) ||
        instance.loader.contains("horizon", true)

    Surface(
        modifier = Modifier.fillMaxWidth().clickable(onClick = onSelect),
        color = if (selected) BLVersionSelected else BLVersionCard,
        shape = RoundedCornerShape(17.dp),
        border = BorderStroke(
            if (selected) 1.4.dp else 1.dp,
            if (selected) Color(0xFFDDE2E8) else BLVersionLine
        )
    ) {
        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Surface(
                    color = if (selected) Color(0xFFE7EBEF) else Color(0xFF252C34),
                    shape = RoundedCornerShape(8.dp)
                ) {
                    Text(
                        "MC  ${instance.mcVersion}",
                        color = if (selected) Color(0xFF11151A) else BLVersionSoft,
                        fontSize = 10.sp,
                        fontWeight = FontWeight.Bold,
                        modifier = Modifier.padding(horizontal = 9.dp, vertical = 6.dp)
                    )
                }
                Spacer(Modifier.weight(1f))
                if (selected) {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                        Icon(Icons.Outlined.CheckCircle, contentDescription = null,
                            tint = BLVersionText, modifier = Modifier.size(14.dp))
                        Text("АКТИВНАЯ", color = BLVersionText, fontSize = 9.sp,
                            fontWeight = FontWeight.ExtraBold, letterSpacing = 0.45.sp)
                    }
                } else {
                    Text(
                        if (instance.isDownloaded) "ГОТОВА" else "НЕ УСТАНОВЛЕНА",
                        color = BLVersionMuted,
                        fontSize = 9.sp,
                        fontWeight = FontWeight.Bold,
                        letterSpacing = 0.35.sp
                    )
                }
            }

            Text(
                instance.name,
                color = BLVersionText,
                fontSize = 17.sp,
                lineHeight = 21.sp,
                fontWeight = FontWeight.Bold,
                maxLines = 2
            )

            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                Surface(color = Color(0xFF252B33), shape = RoundedCornerShape(6.dp)) {
                    Text(
                        loaderLabel,
                        color = BLVersionSoft,
                        fontSize = 8.sp,
                        fontWeight = FontWeight.Bold,
                        modifier = Modifier.padding(horizontal = 7.dp, vertical = 5.dp)
                    )
                }
                Text(
                    if (legacyLoader) "Устаревший загрузчик" else "Minecraft Java Edition",
                    color = BLVersionMuted,
                    fontSize = 10.sp,
                    maxLines = 1
                )
            }

            if (!compact) {
                Box(Modifier.fillMaxWidth().height(1.dp).background(BLVersionLine))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                        Text(
                            if (instance.isDownloaded) "ФАЙЛЫ УСТАНОВЛЕНЫ" else "ТРЕБУЕТСЯ ЗАГРУЗКА",
                            color = BLVersionSoft,
                            fontSize = 8.sp,
                            fontWeight = FontWeight.Bold,
                            letterSpacing = 0.4.sp
                        )
                        Text(
                            if (instance.isDownloaded) "Сборка готова к запуску" else "Выбери сборку для установки",
                            color = BLVersionMuted,
                            fontSize = 9.sp
                        )
                    }
                    if (onEdit != null) {
                        OutlinedButton(
                            onClick = onEdit,
                            modifier = Modifier.height(37.dp),
                            shape = RoundedCornerShape(9.dp),
                            border = BorderStroke(1.dp, BLVersionLine),
                            colors = ButtonDefaults.outlinedButtonColors(contentColor = BLVersionText),
                            contentPadding = PaddingValues(horizontal = 9.dp, vertical = 5.dp)
                        ) {
                            Icon(Icons.Outlined.Edit, contentDescription = null, modifier = Modifier.size(13.dp))
                            Spacer(Modifier.width(4.dp))
                            Text("ИЗМЕНИТЬ", fontSize = 8.sp, fontWeight = FontWeight.Bold)
                        }
                        Spacer(Modifier.width(7.dp))
                    }
                    Button(
                        onClick = { (onPlay ?: onSelect).invoke() },
                        modifier = Modifier.height(37.dp),
                        shape = RoundedCornerShape(9.dp),
                        colors = ButtonDefaults.buttonColors(
                            containerColor = BLVersionButton,
                            contentColor = Color(0xFF101317)
                        ),
                        contentPadding = PaddingValues(horizontal = 11.dp, vertical = 5.dp)
                    ) {
                        Text(
                            if (instance.isDownloaded) "ЗАПУСТИТЬ" else "УСТАНОВИТЬ",
                            fontSize = 8.sp,
                            fontWeight = FontWeight.Bold
                        )
                    }
                }
                if (onDelete != null) {
                    Text(
                        "УДАЛИТЬ СБОРКУ",
                        color = Color(0xFFB7AEB0),
                        fontSize = 8.sp,
                        fontWeight = FontWeight.Bold,
                        letterSpacing = 0.45.sp,
                        modifier = Modifier.align(Alignment.End)
                            .clip(RoundedCornerShape(6.dp))
                            .clickable(onClick = onDelete)
                            .padding(horizontal = 5.dp, vertical = 4.dp)
                    )
                }
            } else {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(
                        if (instance.isDownloaded) "УСТАНОВЛЕНА" else "НЕ УСТАНОВЛЕНА",
                        color = BLVersionMuted,
                        fontSize = 8.sp,
                        fontWeight = FontWeight.Bold,
                        modifier = Modifier.weight(1f)
                    )
                    Text(
                        "ВЫБРАТЬ",
                        color = BLVersionText,
                        fontSize = 9.sp,
                        fontWeight = FontWeight.ExtraBold,
                        letterSpacing = 0.5.sp
                    )
                }
            }
        }
    }
}

@Composable
private fun BLVersionsEmptyState(
    title: String,
    message: String,
    action: String,
    onAction: () -> Unit,
    modifier: Modifier = Modifier
) {
    Surface(
        modifier = modifier.fillMaxWidth(),
        color = BLVersionPanel,
        shape = RoundedCornerShape(18.dp),
        border = BorderStroke(1.dp, BLVersionLine)
    ) {
        Column(
            modifier = Modifier.fillMaxSize().padding(24.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center
        ) {
            Surface(
                color = BLVersionSelected,
                shape = RoundedCornerShape(15.dp),
                border = BorderStroke(1.dp, BLVersionLine)
            ) {
                Icon(
                    Icons.Outlined.Add,
                    contentDescription = null,
                    tint = BLVersionText,
                    modifier = Modifier.padding(14.dp).size(25.dp)
                )
            }
            Spacer(Modifier.height(15.dp))
            Text(title, color = BLVersionText, fontSize = 17.sp, fontWeight = FontWeight.Bold)
            Spacer(Modifier.height(6.dp))
            Text(
                message,
                color = BLVersionMuted,
                fontSize = 11.sp,
                lineHeight = 16.sp,
                textAlign = androidx.compose.ui.text.style.TextAlign.Center
            )
            Spacer(Modifier.height(16.dp))
            OutlinedButton(
                onClick = onAction,
                shape = RoundedCornerShape(10.dp),
                border = BorderStroke(1.dp, BLVersionLine),
                colors = ButtonDefaults.outlinedButtonColors(contentColor = BLVersionText)
            ) {
                Text(action, fontSize = 11.sp, fontWeight = FontWeight.Bold)
            }
        }
    }
}

@Composable
fun BLInstalledVersionsDialog(
    instances: List<Instance>,
    onSelect: (Instance) -> Unit,
    onDismiss: () -> Unit
) {
    var searchQuery by remember { mutableStateOf("") }
    val filtered = remember(instances, searchQuery) {
        instances.filter { instance ->
            searchQuery.isBlank() ||
                instance.name.contains(searchQuery, ignoreCase = true) ||
                instance.mcVersion.contains(searchQuery, ignoreCase = true) ||
                instance.loader.contains(searchQuery, ignoreCase = true)
        }
    }

    Dialog(
        onDismissRequest = onDismiss,
        properties = DialogProperties(usePlatformDefaultWidth = false)
    ) {
        Surface(Modifier.fillMaxSize(), color = BLVersionBg, shape = RoundedCornerShape(0.dp)) {
            Column(
                Modifier.fillMaxSize().padding(horizontal = 17.dp, vertical = 18.dp),
                verticalArrangement = Arrangement.spacedBy(13.dp)
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text(
                            "УСТАНОВЛЕННЫЕ ВЕРСИИ",
                            color = BLVersionText,
                            fontSize = 18.sp,
                            fontWeight = FontWeight.ExtraBold,
                            letterSpacing = 0.4.sp
                        )
                        Text(
                            "${instances.size} сборок готовы к выбору",
                            color = BLVersionMuted,
                            fontSize = 11.sp
                        )
                    }
                    OutlinedButton(
                        onClick = onDismiss,
                        shape = RoundedCornerShape(10.dp),
                        border = BorderStroke(1.dp, BLVersionLine),
                        colors = ButtonDefaults.outlinedButtonColors(contentColor = BLVersionText),
                        contentPadding = PaddingValues(horizontal = 12.dp, vertical = 8.dp)
                    ) {
                        Text("ЗАКРЫТЬ", fontSize = 9.sp, fontWeight = FontWeight.Bold)
                    }
                }

                BLVersionSearchField(
                    value = searchQuery,
                    onValueChange = { searchQuery = it },
                    placeholder = "Найти установленную сборку"
                )

                if (filtered.isEmpty()) {
                    BLVersionsEmptyState(
                        title = if (instances.isEmpty()) "Нет установленных сборок" else "Ничего не найдено",
                        message = if (instances.isEmpty()) {
                            "Сначала создай сборку и установи Minecraft."
                        } else {
                            "Попробуй изменить поисковый запрос."
                        },
                        action = "Очистить поиск",
                        onAction = { searchQuery = "" },
                        modifier = Modifier.weight(1f)
                    )
                } else {
                    LazyColumn(
                        Modifier.weight(1f).fillMaxWidth(),
                        verticalArrangement = Arrangement.spacedBy(10.dp),
                        contentPadding = PaddingValues(bottom = 16.dp)
                    ) {
                        items(filtered, key = { it.id }) { instance ->
                            BLVersionCard(
                                instance = instance,
                                selected = false,
                                onSelect = { onSelect(instance) },
                                onEdit = null,
                                compact = true
                            )
                        }
                    }
                }
            }
        }
    }
}
