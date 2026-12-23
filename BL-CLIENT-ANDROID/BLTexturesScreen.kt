package com.israadev.nuxlauncher.ui.screens

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import com.israadev.nuxlauncher.ui.i18n.Text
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
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.R
import com.israadev.nuxlauncher.core.resourcepack.BountyHudPackManager
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

@Composable
fun BLTexturesScreen(onNavigateBack: () -> Unit, modifier: Modifier = Modifier) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var imported by remember { mutableStateOf(false) }
    var busy by remember { mutableStateOf(false) }
    var status by remember { mutableStateOf("Проверка локального архива BOUNTY HUD…") }
    LaunchedEffect(context) {
        val ready = withContext(Dispatchers.IO) { BountyHudPackManager.isArchiveImported(context) }
        imported = ready
        status = if (ready) {
            "Архив проверен. Нужный набор будет включаться автоматически перед запуском Minecraft."
        } else {
            "Архив ещё не импортирован. Добавь ZIP один раз — дальше клиент выберет пакет сам."
        }
    }
    val picker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            scope.launch {
                busy = true
                status = "Проверка 25 наборов и контрольной суммы…"
                val result = withContext(Dispatchers.IO) {
                    BountyHudPackManager.importArchive(context, uri)
                }
                imported = result.isSuccess
                status = if (result.isSuccess) {
                    "Готово. Архив проверен; версия текстур будет подбираться автоматически."
                } else {
                    result.exceptionOrNull()?.localizedMessage ?: "Не удалось импортировать архив."
                }
                busy = false
            }
        }
    }
    val shape = RoundedCornerShape(16.dp)

    Column(
        modifier.fillMaxSize().background(Color(0xFF080A0D))
            .verticalScroll(rememberScrollState()).padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("ТЕКСТУРЫ", color = Color.White, fontWeight = FontWeight.ExtraBold, fontSize = 19.sp)
                Text("BOUNTY HUD · автоматическая версия", color = Color(0xFFADB6C1), fontSize = 11.sp)
            }
            BLBackAction(onNavigateBack)
        }

        Row(
            Modifier.fillMaxWidth().clip(shape).background(Color(0xFF171C22))
                .border(1.dp, Color(0xFF343C46), shape).padding(12.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Image(
                painter = painterResource(R.drawable.bl_minecraft_world),
                contentDescription = "BOUNTY HUD artwork",
                contentScale = ContentScale.Crop,
                modifier = Modifier.size(width = 102.dp, height = 68.dp).clip(RoundedCornerShape(10.dp))
            )
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("25 версий HUD-пака", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 15.sp)
                Text(BountyHudPackManager.getVersionRangeText(), color = Color(0xFFADB6C1), fontSize = 10.sp)
            }
        }

        Column(Modifier.fillMaxWidth().clip(shape).background(Color(0xFF171C22))
            .border(1.dp, Color(0xFF343C46), shape).padding(13.dp),
            verticalArrangement = Arrangement.spacedBy(9.dp)) {
            Text(
                if (imported) "АРХИВ ПОДКЛЮЧЁН" else "НУЖЕН ОДИН ИМПОРТ",
                color = Color.White, fontWeight = FontWeight.Bold, fontSize = 13.sp
            )
            Text(status, color = Color(0xFFADB6C1), fontSize = 11.sp, lineHeight = 16.sp)
            Button(
                onClick = {
                    picker.launch(arrayOf("application/zip", "application/x-zip-compressed", "application/octet-stream"))
                },
                enabled = !busy,
                modifier = Modifier.fillMaxWidth().height(46.dp),
                shape = RoundedCornerShape(12.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = Color.White,
                    contentColor = Color.Black,
                    disabledContainerColor = Color(0xFF454B54),
                    disabledContentColor = Color.White
                )
            ) {
                Text(if (busy) "ПРОВЕРКА…" else if (imported) "ЗАМЕНИТЬ ZIP-АРХИВ" else "ИМПОРТИРОВАТЬ ZIP-АРХИВ",
                    fontWeight = FontWeight.Bold, fontSize = 11.sp)
            }
        }

        Column(Modifier.fillMaxWidth().clip(shape).background(Color(0xFF11151A))
            .border(1.dp, Color(0xFF303741), shape).padding(13.dp),
            verticalArrangement = Arrangement.spacedBy(5.dp)) {
            Text("КАК РАБОТАЕТ", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            Text("• ZIP импортируется один раз во внутреннюю память клиента.", color = Color(0xFFADB6C1), fontSize = 10.sp)
            Text("• Перед запуском выбирается набор, совпадающий с версией Minecraft.", color = Color(0xFFADB6C1), fontSize = 10.sp)
            Text("• Одновременно включён только один BOUNTY HUD-пак.", color = Color(0xFFADB6C1), fontSize = 10.sp)
            Text("• Внутриигровые сообщения о загрузке не добавляются.", color = Color(0xFFADB6C1), fontSize = 10.sp)
        }
    }
}
