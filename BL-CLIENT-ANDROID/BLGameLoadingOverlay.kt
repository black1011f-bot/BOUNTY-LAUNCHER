package com.israadev.nuxlauncher.ui.components

import android.content.Context
import android.graphics.BitmapFactory
import androidx.compose.foundation.Image
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.rememberScrollState
import androidx.compose.runtime.produceState
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.style.TextAlign
import com.israadev.nuxlauncher.core.instance.InstanceManager
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File
import java.util.zip.ZipFile

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import com.israadev.nuxlauncher.ui.components.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Close
import androidx.compose.material3.Icon
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.ui.i18n.Text
import com.israadev.nuxlauncher.ui.i18n.Tr
import com.israadev.nuxlauncher.ui.theme.AmberUi

private val LOADING_BACKGROUND = Color.Black

/**
 * Layar loading sebelum logo Mojang, bergaya Amber tapi sengaja ringan: latar gelap dengan dua cahaya
 * aksen yang digambar sekali (tidak bergerak, tanpa blur), label kecil "MEMUAT GAME" di kiri atas, nama
 * instance besar di kiri bawah dengan dua pil (versi Minecraft dan loader), kartu tipis berisi baris
 * log terakhir, dan garis tunggu berwarna aksen di bawahnya. Warna aksen mengikuti pilihan pemain.
 *
 * Satu-satunya tombol adalah X kecil di kanan atas, untuk membatalkan dan keluar bila pemain tidak
 * sengaja menekan Main atau salah memilih instance. Tombol layar lain (ikon gerigi, FPS, kontrol)
 * disembunyikan GameScreen selama layar ini tampil dan baru muncul setelah logo Mojang mulai
 * digambar, atau setelah 60 detik bila game macet (saat itu X disembunyikan, keluar lewat gerigi).
 * Tanpa animasi masuk/keluar. Garis tunggu tidak bergerak halus tiap frame: segmennya hanya maju
 * satu langkah tiap 450 ms, supaya JVM yang sedang menyala tidak berebut CPU dengan UI.
 * Ukuran huruf dan garis mengikuti tinggi layar.
 */
@Suppress("UNUSED_PARAMETER")
@Composable
fun GameLoadingOverlay(
    visible: Boolean,
    instanceName: String,
    latestLog: String,
    onClose: () -> Unit,
    modifier: Modifier = Modifier,
    showClose: Boolean = true,
    mcVersion: String = "",
    loaderLabel: String = ""
) {
    if (!visible) return

    val context = LocalContext.current
    // Each Minecraft version carries its own title-screen panorama in its client JAR.
    // Extract the first face once and cache it; no extra image pack or per-version download is needed.
    val panorama = produceState<ImageBitmap?>(initialValue = null, key1 = visible, key2 = mcVersion) {
        value = if (visible && mcVersion.isNotBlank()) {
            loadVersionPanorama(context, mcVersion)
        } else null
    }

    val accent = AmberUi.Accent
    val accentSoft = AmberUi.AccentSoft

    BoxWithConstraints(
        modifier = modifier
            .fillMaxSize()
            .background(LOADING_BACKGROUND)
            // Dua cahaya aksen: besar di kiri bawah (di belakang nama), tipis di kanan atas.
            // Digambar sekali dan tidak pernah berubah, jadi tidak menambah beban saat game menyala.
            .drawBehind {
                val big = maxOf(size.width, size.height)
                drawRect(
                    brush = Brush.radialGradient(
                        colors = listOf(accent.copy(alpha = 0.30f), Color.Transparent),
                        center = Offset(size.width * 0.12f, size.height * 1.02f),
                        radius = big * 0.75f
                    )
                )
                drawRect(
                    brush = Brush.radialGradient(
                        colors = listOf(accentSoft.copy(alpha = 0.10f), Color.Transparent),
                        center = Offset(size.width * 0.92f, size.height * 0.04f),
                        radius = big * 0.50f
                    )
                )
            }
    ) {
        panorama.value?.let { image ->
            Image(
                bitmap = image,
                contentDescription = null,
                contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxSize()
            )
        }
        // Keep the version panorama recognizable while maintaining high text contrast.
        Box(
            modifier = Modifier.fillMaxSize().background(
                Brush.verticalGradient(
                    listOf(
                        Color(0x7605080C),
                        Color(0xA605080C),
                        Color(0xD9080A0E)
                    )
                )
            )
        )

        val screenHeight = maxHeight.value
        val titleSize = (screenHeight * 0.105f).coerceIn(26f, 50f).sp
        val logSize = (screenHeight * 0.036f).coerceIn(12f, 17f).sp
        val labelSize = (screenHeight * 0.03f).coerceIn(10f, 13f).sp
        val barHeight = (screenHeight * 0.016f).coerceIn(5f, 8f).dp
        val edge = (screenHeight * 0.05f).coerceIn(16f, 28f).dp
        val closeSize = (screenHeight * 0.1f).coerceIn(36f, 44f).dp

        // Kiri atas: titik aksen + label kecil
        Row(
            modifier = Modifier
                .align(Alignment.TopStart)
                .padding(top = edge, start = edge)
                .height(closeSize),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Box(
                modifier = Modifier
                    .size(8.dp)
                    .background(accentSoft, CircleShape)
            )
            Spacer(modifier = Modifier.width(10.dp))
            Text(
                text = "ЗАПУСК BOUNTY CLIENT",
                color = Color.White.copy(alpha = 0.70f),
                fontSize = labelSize,
                fontWeight = FontWeight.SemiBold,
                letterSpacing = 2.6.sp,
                maxLines = 1
            )
        }

        // Tombol X: lingkaran kaca tipis berbingkai putih halus.
        if (showClose) {
            Box(
                modifier = Modifier
                    .align(Alignment.TopEnd)
                    .padding(top = edge, end = edge)
                    .size(closeSize)
                    .clip(CircleShape)
                    .background(Color.White.copy(alpha = 0.10f))
                    .border(1.dp, Color.White.copy(alpha = 0.34f), CircleShape)
                    .clickable(onClick = onClose),
                contentAlignment = Alignment.Center
            ) {
                Icon(
                    imageVector = Icons.Outlined.Close,
                    contentDescription = Tr.t("Batal dan keluar"),
                    tint = Color.White,
                    modifier = Modifier.size(closeSize * 0.48f)
                )
            }
        }

        Column(
            modifier = Modifier
                .align(Alignment.Center)
                .widthIn(max = 660.dp)
                .fillMaxWidth()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = edge, vertical = edge * 0.45f),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(edge * 0.30f)
        ) {
            Text(
                text = instanceName,
                color = Color.White,
                fontWeight = FontWeight.Bold,
                fontSize = titleSize,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                textAlign = TextAlign.Center
            )
            if (mcVersion.isNotBlank() || loaderLabel.isNotBlank()) {
                Row(
                    modifier = Modifier.fillMaxWidth().padding(top = edge * 0.3f),
                    horizontalArrangement = Arrangement.Center
                ) {
                    if (mcVersion.isNotBlank()) LoadingPill(mcVersion, logSize)
                    if (loaderLabel.isNotBlank()) LoadingPill(loaderLabel, logSize)
                }
            }
            Spacer(modifier = Modifier.height(edge * 0.6f))

            // Clean branded launch state: never expose technical logs to the player.
            val cardShape = RoundedCornerShape(18.dp)
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(
                        Brush.verticalGradient(
                            listOf(
                                Color.White.copy(alpha = 0.16f),
                                Color.White.copy(alpha = 0.055f),
                                Color(0xC8080A0D)
                            )
                        ),
                        cardShape
                    )
                    .border(
                        1.dp,
                        Brush.linearGradient(
                            listOf(Color.White.copy(alpha = 0.48f), Color.White.copy(alpha = 0.12f), Color.White.copy(alpha = 0.28f))
                        ),
                        cardShape
                    )
                    .padding(horizontal = 22.dp, vertical = 18.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(9.dp)
            ) {
                Text(
                    text = "ВХОД В ИГРУ",
                    color = Color.White,
                    fontSize = labelSize,
                    fontWeight = FontWeight.ExtraBold,
                    letterSpacing = 1.5.sp,
                    textAlign = TextAlign.Center
                )
                Text(
                    text = "Подготавливаем Minecraft и загружаем выбранный мир.",
                    color = Color.White.copy(alpha = 0.90f),
                    fontSize = logSize,
                    fontWeight = FontWeight.Medium,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                    textAlign = TextAlign.Center
                )
                Text(
                    text = "Не закрывай BOUNTY CLIENT",
                    color = Color.White.copy(alpha = 0.62f),
                    fontSize = labelSize,
                    fontWeight = FontWeight.SemiBold,
                    textAlign = TextAlign.Center
                )
            }
            Spacer(modifier = Modifier.height(edge * 0.18f))

            // Garis tunggu tanpa persentase (launcher tidak tahu seberapa jauh JVM memuat)
            AmberWaitBar(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(barHeight)
                    .clip(CircleShape),
                color = accentSoft,
                trackColor = Color.White.copy(alpha = 0.12f)
            )
        }
    }
}


private suspend fun loadVersionPanorama(context: Context, version: String): ImageBitmap? =
    withContext(Dispatchers.IO) {
        val safeVersion = version.takeIf { it.matches(Regex("[A-Za-z0-9._-]{1,48}")) }
            ?: return@withContext null
        val jar = File(
            File(InstanceManager.getVersionsDir(context), safeVersion),
            "$safeVersion.jar"
        )
        if (!jar.isFile || jar.length() <= 0L) return@withContext null

        val cacheDir = File(context.cacheDir, "bl-version-panoramas")
        if (!cacheDir.exists()) cacheDir.mkdirs()
        val cached = File(cacheDir, "$safeVersion-panorama.png")
        if (cached.isFile && cached.length() > 0L) {
            BitmapFactory.decodeFile(cached.absolutePath)?.let {
                return@withContext it.asImageBitmap()
            }
            cached.delete()
        }

        runCatching {
            ZipFile(jar).use { zip ->
                val candidateNames = listOf(
                    "assets/minecraft/textures/gui/title/background/panorama_0.png",
                    "assets/minecraft/textures/gui/title/background/panorama0.png",
                    "assets/minecraft/textures/gui/title/panorama_0.png",
                    "assets/minecraft/textures/gui/title/panorama0.png"
                )
                var selected = candidateNames.firstNotNullOfOrNull { zip.getEntry(it) }
                if (selected == null) {
                    val entries = zip.entries()
                    while (entries.hasMoreElements()) {
                        val entry = entries.nextElement()
                        val name = entry.name.lowercase()
                        val isTitlePanorama = name.contains("gui/title") &&
                            name.contains("panorama") &&
                            (name.endsWith("_0.png") || name.endsWith("0.png"))
                        if (isTitlePanorama && !entry.isDirectory) {
                            selected = entry
                            break
                        }
                    }
                }
                val entry = selected ?: return@use null
                val temporary = File(cacheDir, "$safeVersion-panorama.tmp")
                zip.getInputStream(entry).use { input ->
                    temporary.outputStream().use { output -> input.copyTo(output) }
                }
                if (cached.exists()) cached.delete()
                if (!temporary.renameTo(cached)) {
                    temporary.copyTo(cached, overwrite = true)
                    temporary.delete()
                }
                BitmapFactory.decodeFile(cached.absolutePath)?.asImageBitmap()
            }
        }.getOrNull()
    }

/** Pil kecil berwarna aksen untuk versi Minecraft dan loader. */
@Composable
private fun LoadingPill(text: String, fontSize: TextUnit) {
    Box(
        modifier = Modifier
            .background(Color.White.copy(alpha = 0.10f), CircleShape)
            .border(1.dp, Color.White.copy(alpha = 0.22f), CircleShape)
            .padding(horizontal = 11.dp, vertical = 3.dp)
    ) {
        Text(
            text = text,
            color = Color.White.copy(alpha = 0.92f),
            fontSize = fontSize,
            fontWeight = FontWeight.SemiBold,
            maxLines = 1
        )
    }
}
