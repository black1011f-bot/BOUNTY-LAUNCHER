#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.17: English default and fullscreen download UI."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel):
    p = APP / rel
    if not p.is_file():
        raise SystemExit("Missing required source: " + rel)
    return p.read_text(encoding="utf-8")

def write(rel, data):
    p = APP / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(data, encoding="utf-8")

# English is the first-launch default; a user's explicit saved choice is preserved.
tr_rel = JAVA + "/ui/i18n/Tr.kt"
tr = read(tr_rel)
tr = tr.replace("const val DEFAULT_CHOICE = RU", "const val DEFAULT_CHOICE = EN", 1)
tr = tr.replace("var effective: String = RU", "var effective: String = EN", 1)
tr = tr.replace("else -> RU\n        }\n    }\n\n    private fun apply", "else -> EN\n        }\n    }\n\n    private fun apply", 1)
if "const val DEFAULT_CHOICE = EN" not in tr or "var effective: String = EN" not in tr:
    raise SystemExit("English default language patch failed.")
write(tr_rel, tr)

# Edge-to-edge landscape download screen with user-selected wallpaper.
rel = JAVA + "/ui/dialogs/NuxDownloadProgressDialog.kt"
src = read(rel)
start = src.find("@Composable\nfun NuxDownloadProgressDialog(")
end = src.find("\n@Composable\nfun DownloadMiniBar", start)
if start < 0 or end < 0:
    raise SystemExit("Download composable anchors not found.")
extra_imports = [
    "import androidx.activity.compose.BackHandler",
    "import androidx.compose.foundation.Image",
    "import androidx.compose.foundation.layout.height",
    "import androidx.compose.material3.Button",
    "import androidx.compose.material3.ButtonDefaults",
    "import androidx.compose.material3.LinearProgressIndicator",
    "import androidx.compose.material3.OutlinedButton",
    "import androidx.compose.ui.graphics.asImageBitmap",
    "import androidx.compose.ui.graphics.FilterQuality",
    "import androidx.compose.ui.layout.ContentScale",
    "import androidx.compose.ui.platform.LocalContext",
    "import androidx.compose.runtime.getValue",
    "import androidx.compose.runtime.produceState",
    "import kotlinx.coroutines.Dispatchers",
    "import kotlinx.coroutines.withContext",
    "import java.io.File",
]
for item in extra_imports:
    if item not in src:
        src = src.replace(
            "import androidx.compose.foundation.layout.fillMaxSize\\n",
            "import androidx.compose.foundation.layout.fillMaxSize\\n" + item + "\\n", 1
        )
start = src.find("@Composable\nfun NuxDownloadProgressDialog(")
end = src.find("\n@Composable\nfun DownloadMiniBar", start)
replacement = r'''@Composable
fun NuxDownloadProgressDialog(
    instanceName: String,
    progress: Float,
    message: String,
    paused: Boolean,
    onDismissRequest: () -> Unit,
    onPauseResume: () -> Unit,
    onCancel: () -> Unit
) {
    val fraction = progress.coerceIn(0f, 1f)
    val percent = (fraction * 100f).toInt()
    val context = androidx.compose.ui.platform.LocalContext.current
    val wallpaper by androidx.compose.runtime.produceState<androidx.compose.ui.graphics.ImageBitmap?>(
        initialValue = null, key1 = Unit
    ) {
        value = kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO) {
            val file = java.io.File(context.filesDir, "home_bg")
            if (!file.isFile || file.length() <= 0L) null
            else runCatching {
                android.graphics.BitmapFactory.decodeFile(file.absolutePath)?.asImageBitmap()
            }.getOrNull()
        }
    }

    // The active download stays on screen until it completes or the user cancels it.
    androidx.activity.compose.BackHandler(enabled = true) { }
    androidx.compose.ui.window.Dialog(
        onDismissRequest = {},
        properties = androidx.compose.ui.window.DialogProperties(
            usePlatformDefaultWidth = false,
            dismissOnBackPress = false,
            dismissOnClickOutside = false
        )
    ) {
        Box(Modifier.fillMaxSize().background(Color(0xFF050609))) {
            wallpaper?.let { bitmap ->
                androidx.compose.foundation.Image(
                    bitmap = bitmap,
                    contentDescription = null,
                    contentScale = androidx.compose.ui.layout.ContentScale.Crop,
                    filterQuality = androidx.compose.ui.graphics.FilterQuality.High,
                    modifier = Modifier.fillMaxSize()
                )
            }
            Box(
                Modifier.fillMaxSize().background(
                    Brush.verticalGradient(
                        listOf(Color.Black.copy(alpha = 0.30f), Color.Transparent, Color.Black.copy(alpha = 0.70f))
                    )
                )
            )
            Text(
                "BOUNTY CLIENT",
                color = Color.White.copy(alpha = 0.90f),
                fontSize = 11.sp,
                fontWeight = FontWeight.ExtraBold,
                letterSpacing = 1.8.sp,
                modifier = Modifier.align(Alignment.TopStart).padding(start = 28.dp, top = 24.dp)
            )
            Column(
                Modifier.align(Alignment.BottomStart)
                    .fillMaxWidth(0.74f)
                    .widthIn(max = 700.dp)
                    .padding(start = 28.dp, end = 20.dp, bottom = 26.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Text(
                    if (paused) "DOWNLOAD PAUSED" else "DOWNLOADING MINECRAFT",
                    color = Color.White, fontSize = 11.sp,
                    fontWeight = FontWeight.ExtraBold, letterSpacing = 1.2.sp
                )
                Text(
                    instanceName, color = Color.White, fontSize = 23.sp,
                    lineHeight = 28.sp, fontWeight = FontWeight.Bold,
                    maxLines = 1, overflow = TextOverflow.Ellipsis
                )
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("$percent%", color = Color.White, fontSize = 18.sp, fontWeight = FontWeight.Bold)
                    Spacer(Modifier.width(12.dp))
                    Text(
                        message.ifBlank { if (paused) "Waiting to resume" else "Preparing game files" },
                        color = Color.White.copy(alpha = 0.86f), fontSize = 12.sp,
                        maxLines = 2, overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.weight(1f)
                    )
                }
                LinearProgressIndicator(
                    progress = { fraction },
                    modifier = Modifier.fillMaxWidth().height(6.dp).clip(RoundedCornerShape(20.dp)),
                    color = Color.White, trackColor = Color.White.copy(alpha = 0.28f)
                )
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    OutlinedButton(
                        onClick = onPauseResume,
                        modifier = Modifier.height(44.dp),
                        shape = RoundedCornerShape(13.dp),
                        border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.72f)),
                        colors = ButtonDefaults.outlinedButtonColors(
                            containerColor = Color.Black.copy(alpha = 0.38f), contentColor = Color.White
                        )
                    ) {
                        Text(if (paused) "CONTINUE" else "PAUSE", fontSize = 11.sp, fontWeight = FontWeight.Bold)
                    }
                    Button(
                        onClick = onCancel,
                        modifier = Modifier.height(44.dp),
                        shape = RoundedCornerShape(13.dp),
                        colors = ButtonDefaults.buttonColors(
                            containerColor = Color.White, contentColor = Color(0xFF080A0D)
                        )
                    ) {
                        Text("CANCEL DOWNLOAD", fontSize = 11.sp, fontWeight = FontWeight.Bold)
                    }
                }
            }
        }
    }
}
'''
src = src[:start] + replacement + src[end:]
write(rel, src)

# Update exact phrases in the two BOUNTY dictionaries, then copy them into app assets.
def merge(path, entries):
    lines = path.read_text(encoding="utf-8").splitlines()
    for key, value in entries:
        row = key + "\t" + value
        matches = [i for i, line in enumerate(lines) if line.partition("\t")[0] == key]
        if matches:
            for i in matches: lines[i] = row
        else:
            lines.append(row)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

en = ROOT / "BL-CLIENT-ANDROID/assets/bl_en_ui.tsv"
ru = ROOT / "BL-CLIENT-ANDROID/assets/bl_ru_ui.tsv"
merge(en, [
    ("DOWNLOAD PAUSED", "DOWNLOAD PAUSED"),
    ("DOWNLOADING MINECRAFT", "DOWNLOADING MINECRAFT"),
    ("CONTINUE", "CONTINUE"), ("PAUSE", "PAUSE"),
    ("CANCEL DOWNLOAD", "CANCEL DOWNLOAD"),
    ("Preparing game files", "Preparing game files"),
    ("Waiting to resume", "Waiting to resume")
])
merge(ru, [
    ("DOWNLOAD PAUSED", "Загрузка приостановлена"),
    ("DOWNLOADING MINECRAFT", "Загрузка Minecraft"),
    ("CONTINUE", "Продолжить"), ("PAUSE", "Пауза"),
    ("CANCEL DOWNLOAD", "Отменить загрузку"),
    ("Preparing game files", "Подготовка файлов игры"),
    ("Waiting to resume", "Ожидание продолжения")
])
for source, target in [
    (en, APP / "src/main/assets/bl_en_ui.tsv"),
    (ru, APP / "src/main/assets/lang/ru/bl-client.tsv")
]:
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")

print("BOUNTY CLIENT 1.0.17: English first-launch default; fullscreen landscape download screen; real progress, pause/resume and cancel controls.")
