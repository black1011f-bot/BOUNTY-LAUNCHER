package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Add
import androidx.compose.material.icons.outlined.CheckCircle
import androidx.compose.material.icons.outlined.Edit
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import com.israadev.nuxlauncher.core.models.Instance

private val BLVersionBg = Color(0xFF08090B)
private val BLVersionCard = Color(0xFF14171C)
private val BLVersionLine = Color(0xFF30343B)
private val BLVersionText = Color(0xFFF2F3F5)
private val BLVersionMuted = Color(0xFF9BA1AA)

@Composable
fun BLVersionsPage(
    instances: List<Instance>,
    selectedId: String?,
    onSelect: (Instance) -> Unit,
    onCreate: () -> Unit,
    onEdit: (Instance) -> Unit,
    modifier: Modifier = Modifier
) {
    var searchQuery by remember { mutableStateOf("") }
    val filteredInstances = remember(instances, searchQuery) {
        if (searchQuery.isBlank()) instances
        else instances.filter { instance ->
            instance.name.contains(searchQuery, ignoreCase = true) ||
                instance.mcVersion.contains(searchQuery, ignoreCase = true) ||
                instance.loader.contains(searchQuery, ignoreCase = true)
        }
    }
    Column(
        modifier.fillMaxSize().background(BLVersionBg)
            .padding(start = 16.dp, end = 16.dp, top = 18.dp, bottom = 10.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        Column(
            modifier = Modifier.fillMaxWidth(),
            verticalArrangement = Arrangement.spacedBy(7.dp)
        ) {
            Text("ВЕРСИИ MINECRAFT", color = BLVersionText,
                fontSize = 21.sp, fontWeight = FontWeight.ExtraBold, letterSpacing = 0.3.sp)
            Text("Установленные версии и игровые сборки", color = BLVersionMuted, fontSize = 12.sp)
            Button(
                onClick = onCreate,
                modifier = Modifier.fillMaxWidth().height(48.dp),
                shape = RoundedCornerShape(12.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = Color(0xFF353D47), contentColor = Color.White
                ),
                contentPadding = PaddingValues(horizontal = 13.dp, vertical = 9.dp)
            ) {
                Icon(Icons.Outlined.Add, contentDescription = null, modifier = Modifier.size(18.dp))
                Spacer(Modifier.width(8.dp))
                Text("СОЗДАТЬ СБОРКУ", fontSize = 12.sp, fontWeight = FontWeight.Bold)
            }
        }

        OutlinedTextField(
            value = searchQuery,
            onValueChange = { searchQuery = it },
            modifier = Modifier.fillMaxWidth(),
            singleLine = true,
            placeholder = { Text("Поиск по названию, версии или загрузчику", color = BLVersionMuted) },
            shape = RoundedCornerShape(12.dp)
        )

        if (instances.isEmpty()) {
            Surface(
                modifier = Modifier.fillMaxWidth().weight(1f),
                color = BLVersionCard,
                shape = RoundedCornerShape(18.dp),
                border = androidx.compose.foundation.BorderStroke(1.dp, BLVersionLine)
            ) {
                Column(
                    Modifier.fillMaxSize().padding(24.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.Center
                ) {
                    Text("Пока нет версий", color = BLVersionText,
                        fontSize = 17.sp, fontWeight = FontWeight.Bold)
                    Spacer(Modifier.height(7.dp))
                    Text("Создай первую сборку Minecraft, выбрав версию и загрузчик.",
                        color = BLVersionMuted, fontSize = 12.sp)
                    Spacer(Modifier.height(16.dp))
                    OutlinedButton(onClick = onCreate) { Text("Создать сборку") }
                }
            }
        } else if (filteredInstances.isEmpty()) {
            Surface(
                modifier = Modifier.fillMaxWidth().weight(1f),
                color = BLVersionCard,
                shape = RoundedCornerShape(16.dp),
                border = androidx.compose.foundation.BorderStroke(1.dp, BLVersionLine)
            ) {
                Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                    Text("Ничего не найдено", color = BLVersionMuted, fontSize = 13.sp)
                }
            }
        } else {
            LazyColumn(
                modifier = Modifier.weight(1f),
                verticalArrangement = Arrangement.spacedBy(9.dp),
                contentPadding = PaddingValues(bottom = 16.dp)
            ) {
                items(filteredInstances, key = { it.id }) { instance ->
                    val active = instance.id == selectedId
                    Row(
                        Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp))
                            .background(if (active) Color(0xFF20242B) else BLVersionCard)
                            .border(
                                if (active) 1.4.dp else 1.dp,
                                if (active) Color(0xFFE7E9ED) else BLVersionLine,
                                RoundedCornerShape(16.dp)
                            )
                            .clickable { onSelect(instance) }
                            .padding(horizontal = 14.dp, vertical = 13.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                            Text(instance.name, color = BLVersionText,
                                fontSize = 14.sp, fontWeight = FontWeight.Bold)
                            Text("Minecraft ${instance.mcVersion}  ·  ${if (instance.loader.contains("rust", true) || instance.loader.contains("starling", true) || instance.loader.contains("horizon", true)) "Устаревшая сборка" else instance.loader.uppercase()}",
                                color = BLVersionMuted, fontSize = 10.sp)
                            Text(
                                if (instance.isDownloaded) "ФАЙЛЫ УСТАНОВЛЕНЫ" else "ТРЕБУЕТСЯ УСТАНОВКА",
                                color = if (instance.isDownloaded) BLVersionText else BLVersionMuted,
                                fontSize = 10.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.35.sp
                            )
                        }
                        if (active) {
                            Icon(Icons.Outlined.CheckCircle, contentDescription = "Выбрано",
                                tint = BLVersionText, modifier = Modifier.size(20.dp))
                        } else {
                            OutlinedButton(
                                onClick = { onEdit(instance) },
                                modifier = Modifier.height(42.dp),
                                shape = RoundedCornerShape(10.dp),
                                border = androidx.compose.foundation.BorderStroke(1.dp, BLVersionLine),
                                colors = ButtonDefaults.outlinedButtonColors(contentColor = BLVersionText),
                                contentPadding = PaddingValues(horizontal = 10.dp, vertical = 7.dp)
                            ) {
                                Icon(Icons.Outlined.Edit, contentDescription = null, modifier = Modifier.size(15.dp))
                                Spacer(Modifier.width(5.dp))
                                Text("ИЗМЕНИТЬ", fontSize = 10.sp, fontWeight = FontWeight.Bold)
                            }
                        }
                    }
                }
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
    Dialog(onDismissRequest = onDismiss, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        Surface(Modifier.fillMaxSize(), color = BLVersionBg, shape = RoundedCornerShape(0.dp)) {
            Column(Modifier.fillMaxSize().padding(horizontal = 22.dp, vertical = 18.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text("УСТАНОВЛЕННЫЕ ВЕРСИИ", color = BLVersionText,
                            fontSize = 21.sp, fontWeight = FontWeight.ExtraBold, letterSpacing = 0.6.sp)
                        Text("Выбери версию Minecraft для запуска",
                            color = BLVersionMuted, fontSize = 11.sp)
                    }
                    Button(onClick = onDismiss, shape = RoundedCornerShape(11.dp),
                        colors = ButtonDefaults.buttonColors(
                            containerColor = Color(0xFF252A31), contentColor = Color.White
                        )) {
                        Text("ЗАКРЫТЬ", fontSize = 10.sp, fontWeight = FontWeight.Bold)
                    }
                }
                Spacer(Modifier.height(15.dp))
                Box(Modifier.fillMaxWidth().height(1.dp).background(Color.White.copy(alpha = 0.12f)))
                Spacer(Modifier.height(12.dp))
                if (instances.isEmpty()) {
                    Box(Modifier.weight(1f).fillMaxWidth(), contentAlignment = Alignment.Center) {
                        Column(horizontalAlignment = Alignment.CenterHorizontally) {
                            Text("ПОКА НЕТ УСТАНОВЛЕННЫХ ВЕРСИЙ", color = BLVersionText,
                                fontSize = 14.sp, fontWeight = FontWeight.Bold)
                            Spacer(Modifier.height(7.dp))
                            Text("Создай сборку и дождись завершения загрузки Minecraft.",
                                color = BLVersionMuted, fontSize = 11.sp)
                        }
                    }
                } else {
                    LazyColumn(
                        Modifier.weight(1f).fillMaxWidth(),
                        verticalArrangement = Arrangement.spacedBy(9.dp),
                        contentPadding = PaddingValues(bottom = 16.dp)
                    ) {
                        items(instances, key = { it.id }) { instance ->
                            Row(
                                Modifier.fillMaxWidth().clip(RoundedCornerShape(15.dp))
                                    .background(Color(0xFF14181E))
                                    .border(1.dp, BLVersionLine, RoundedCornerShape(15.dp))
                                    .clickable { onSelect(instance) }
                                    .padding(horizontal = 15.dp, vertical = 13.dp),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Column(Modifier.weight(1f)) {
                                    Text(instance.name, color = BLVersionText,
                                        fontSize = 14.sp, fontWeight = FontWeight.Bold)
                                    Spacer(Modifier.height(3.dp))
                                    Text("Minecraft ${instance.mcVersion}  /  ${instance.loader.uppercase()}",
                                        color = BLVersionMuted, fontSize = 10.sp)
                                }
                                Text("ВЫБРАТЬ", color = BLVersionText,
                                    fontSize = 9.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.4.sp)
                            }
                        }
                    }
                }
            }
        }
    }
}
