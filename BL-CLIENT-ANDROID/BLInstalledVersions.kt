package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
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

@Composable
fun BLInstalledVersionsDialog(
    instances: List<Instance>,
    onSelect: (Instance) -> Unit,
    onDismiss: () -> Unit
) {
    Dialog(onDismissRequest = onDismiss, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        Surface(Modifier.fillMaxSize(), color = Color(0xFF080A0D), shape = RoundedCornerShape(0.dp)) {
            Column(Modifier.fillMaxSize().padding(horizontal = 22.dp, vertical = 18.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text("УСТАНОВЛЕННЫЕ СБОРКИ", color = Color.White,
                            fontSize = 21.sp, fontWeight = FontWeight.ExtraBold, letterSpacing = 0.6.sp)
                        Text("Версии Minecraft, которые уже загружены на устройство",
                            color = Color(0xFF9FA6B0), fontSize = 11.sp)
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
                            Text("ПОКА НЕТ УСТАНОВЛЕННЫХ СБОРОК", color = Color.White,
                                fontSize = 14.sp, fontWeight = FontWeight.Bold)
                            Spacer(Modifier.height(7.dp))
                            Text("Создай сборку и дождись завершения загрузки Minecraft.",
                                color = Color(0xFF9FA6B0), fontSize = 11.sp)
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
                                    .border(1.dp, Color(0xFF303640), RoundedCornerShape(15.dp))
                                    .clickable { onSelect(instance) }
                                    .padding(horizontal = 15.dp, vertical = 13.dp),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Column(Modifier.weight(1f)) {
                                    Text(instance.name, color = Color.White,
                                        fontSize = 14.sp, fontWeight = FontWeight.Bold)
                                    Spacer(Modifier.height(3.dp))
                                    Text("Minecraft ${instance.mcVersion}  /  ${instance.loader.uppercase()}",
                                        color = Color(0xFF9FA6B0), fontSize = 10.sp)
                                }
                                Text("УСТАНОВЛЕНО", color = Color(0xFFE2E5EA),
                                    fontSize = 9.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.4.sp)
                            }
                        }
                    }
                }
            }
        }
    }
}
