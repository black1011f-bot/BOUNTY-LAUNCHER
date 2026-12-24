#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.21: controls, FPS sync, skin import, tutorial, and legacy texture-pack fixes."""
from pathlib import Path
import re
import textwrap
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("1.0.21 required source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, value: str) -> None:
    path = APP / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")

def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)

# A. Remove the second About entry from Settings. The one public entry remains in the
# shared BOUNTY hamburger and opens the global NuxAboutDialog.
settings_rel = JAVA + "/ui/screens/SettingsScreen.kt"
settings = read(settings_rel)
about_title = 'title = "Tentang & lisensi"'
about_at = settings.find(about_title)
if about_at >= 0:
    about_start = settings.rfind("SettingActionRow(", 0, about_at)
    about_end = settings.find("SettingDivider()", about_at)
    if about_start >= 0 and about_end >= 0:
        settings = settings[:about_start] + settings[about_end + len("SettingDivider()"):]
write(settings_rel, settings)

# B. Actually apply the selected BOUNTY graphics profile to Minecraft options.txt at launch,
# then read back the user's in-game changes before returning to the launcher.
game_rel = JAVA + "/GameActivity.kt"
game = read(game_rel)
if "import com.israadev.nuxlauncher.core.settings.BLGraphicsPrefs" not in game:
    game = once(
        game,
        "import com.israadev.nuxlauncher.core.settings.SettingsManager\n",
        "import com.israadev.nuxlauncher.core.settings.SettingsManager\nimport com.israadev.nuxlauncher.core.settings.BLGraphicsPrefs\n",
        "Minecraft graphics profile import"
    )
exit_anchor = "        terminateGameProcess()\n"
exit_at = game.rfind(exit_anchor)
if exit_at < 0:
    raise SystemExit("Minecraft exit handler anchor is missing.")
sync_block = """        // Read back Minecraft options after the game closes.
        runCatching {
            BLGraphicsPrefs.readOptions(this, File(gameDirPath))?.let {
                BLGraphicsPrefs.save(this, it)
            }
        }
"""
if "BLGraphicsPrefs.readOptions(this, File(gameDirPath))" not in game:
    game = game[:exit_at] + sync_block + game[exit_at:]
write(game_rel, game)
if "BLGraphicsPrefs.applyToOptions(this@GameActivity)" not in game:
    raise SystemExit("The Minecraft graphics profile is not applied during game launch.")

# Pass the selected instance to FPS settings so it can inspect that instance's options.txt.
dashboard_rel = JAVA + "/ui/screens/DashboardScreen.kt"
dashboard = read(dashboard_rel)

# Remove the forced auto-install of the old mandatory texture pack.
dashboard = dashboard.replace(
    "import com.israadev.nuxlauncher.core.resourcepack.BLRequiredResourcePack\n",
    ""
)
dashboard = dashboard.replace(
    "    fun startInstance(inst: Instance, requiredPackVerified: Boolean = false) {",
    "    fun startInstance(inst: Instance) {"
)
pack_start = dashboard.find("        if (!requiredPackVerified) {")
if pack_start >= 0:
    pack_end = dashboard.find(
        "        val isFullyDownloaded = inst.isDownloaded && InstanceManager.isInstanceDownloaded(context, inst)",
        pack_start
    )
    if pack_end < 0:
        raise SystemExit("Legacy required texture-pack gate end was not found.")
    dashboard = dashboard[:pack_start] + dashboard[pack_end:]
old_fps_route = '''                            "fps", "graphics" -> BLFpsSettingsScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )'''
new_fps_route = '''                            "fps", "graphics" -> BLFpsSettingsScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize(),
                                instance = selectedInstance
                            )'''
dashboard = once(dashboard, old_fps_route, new_fps_route, "pass selected Minecraft instance into FPS settings")
write(dashboard_rel, dashboard)
for obsolete in (
    APP / "src/main/assets/bl_required_pack.zip",
    APP / "src/main/java/com/israadev/nuxlauncher/core/resourcepack/BLRequiredResourcePack.kt"
):
    if obsolete.exists():
        obsolete.unlink()

fps_rel = JAVA + "/ui/screens/BLFpsSettingsScreen.kt"
fps = read(fps_rel)
if "LaunchedEffect(instance?.id)" not in fps:
    fps = once(
        fps,
        "    val scope = rememberCoroutineScope()\n",
        """    val scope = rememberCoroutineScope()
    LaunchedEffect(instance?.id) {
        if (instance != null) {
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
""",
        "immediately import settings from the selected Minecraft instance"
    )
write(fps_rel, fps)

# C. Safer ready-made 2/3/4 finger arrangements. Four-finger places attack/use at the
# upper-right index position, jump at upper-left, movement lower-left, and leaves lower-right
# clear for camera control by the right thumb.
preset_root = ROOT / "BL-CLIENT-ANDROID/BLFingerControlPresets.kt"
if not preset_root.is_file():
    raise SystemExit("BOUNTY finger preset source is missing.")
presets = preset_root.read_text(encoding="utf-8")
presets = presets.replace('"mouse_attack" to (88f to 23f)', '"mouse_attack" to (84f to 20f)')
presets = presets.replace('"mouse_use" to (75.5f to 84f)', '"mouse_use" to (78f to 80f)')
presets = presets.replace('"mouse_attack" to (86f to 20f)', '"mouse_attack" to (82f to 20f)')
presets = presets.replace('"mouse_use" to (96f to 20f)', '"mouse_use" to (94f to 20f)')
presets = presets.replace(
    "Движение и камера большими; атака, использование и прыжок указательными.",
    "Большие пальцы: движение и камера. Указательные: прыжок сверху слева, атака и использование сверху справа."
)
preset_rel = JAVA + "/ui/screens/BLFingerControlPresets.kt"
preset_target = APP / preset_rel
preset_target.parent.mkdir(parents=True, exist_ok=True)
preset_target.write_text(presets, encoding="utf-8")


# Add working 2/3/4-finger preset selection inside the actual BOUNTY control editor.
editor_rel = JAVA + "/ui/screens/CustomGuiEditorScreen.kt"
editor = read(editor_rel)
editor = once(
    editor,
    "    var showResetConfirmDialog by remember { mutableStateOf(false) }\n",
    "    var showResetConfirmDialog by remember { mutableStateOf(false) }\n    var showFingerPresets by remember { mutableStateOf(false) }\n",
    "finger preset dialog state"
)
editor = once(
    editor,
    "            )\n        }\n\n        // 4. Dialog pengaturan tombol (bertab), dibuka dengan mengetuk tombol.\n",
    """            )
            Box(
                modifier = Modifier
                    .align(Alignment.TopEnd)
                    .padding(top = 14.dp, end = 16.dp)
                    .background(Color(0xFF171717), RoundedCornerShape(10.dp))
                    .border(1.dp, Color.White.copy(alpha = 0.24f), RoundedCornerShape(10.dp))
                    .clickable { showFingerPresets = true }
                    .padding(horizontal = 10.dp, vertical = 8.dp)
            ) {
                Text("2 / 3 / 4 ПАЛЬЦА", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 10.sp)
            }
        }

        // 4. Dialog pengaturan tombol (bertab), dibuka dengan mengetuk tombol.
""",
    "finger preset launcher button"
)
editor = once(
    editor,
    "    // Reset Confirmation Dialog\n    if (showResetConfirmDialog) {\n",
    """    if (showFingerPresets) {
        BLFingerControlPresetDialog(
            onDismiss = { showFingerPresets = false },
            onApply = { fingers ->
                val updated = bountyFingerPreset(buttonsList, fingers)
                buttonsList = updated
                ControlLayoutManager.saveButtons(context, updated)
                showFingerPresets = false
                Toast.makeText(context, "Раскладка для $fingers пальцев применена", Toast.LENGTH_SHORT).show()
            }
        )
    }

    // Reset Confirmation Dialog
    if (showResetConfirmDialog) {
""",
    "finger preset dialog renderer"
)
editor = editor.replace("Color(0xFFFFD60A)", "Color.White")
editor = editor.replace("Color(0xFFE9E4CC)", "Color(0xFFDCE2EA)")
write(editor_rel, editor)

# D. Make the floating in-game hamburger draggable. Long-press and drag moves it;
# a normal tap still opens the same GameMenuSheet.
button_rel = JAVA + "/BLClientMenuButton.kt"
button = r'''package com.israadev.nuxlauncher

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectDragGesturesAfterLongPress
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Menu
import androidx.compose.material3.Icon
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.dp
import kotlin.math.roundToInt

@Composable
fun BLClientMenuButton(
    modifier: Modifier = Modifier,
    onClick: () -> Unit
) {
    val context = LocalContext.current
    val configuration = LocalConfiguration.current
    val density = LocalDensity.current
    val prefs = remember(context) { context.getSharedPreferences("bl_client_ui", android.content.Context.MODE_PRIVATE) }
    var offsetX by remember(context) { mutableFloatStateOf(prefs.getFloat("game_menu_x_dp", 0f)) }
    var offsetY by remember(context) { mutableFloatStateOf(prefs.getFloat("game_menu_y_dp", 0f)) }
    val shape = RoundedCornerShape(13.dp)
    Box(
        modifier = modifier
            .offset { IntOffset((offsetX * density.density).roundToInt(), (offsetY * density.density).roundToInt()) }
            .size(42.dp)
            .clip(shape)
            .background(Color(0xD90C1016))
            .border(1.dp, Color.White.copy(alpha = 0.30f), shape)
            .pointerInput(configuration.screenWidthDp, configuration.screenHeightDp) {
                detectDragGesturesAfterLongPress(
                    onDrag = { change, dragAmount ->
                        change.consume()
                        val maxLeft = -(configuration.screenWidthDp - 66).coerceAtLeast(0).toFloat()
                        val maxDown = (configuration.screenHeightDp - 66).coerceAtLeast(0).toFloat()
                        offsetX = (offsetX + dragAmount.x / density.density).coerceIn(maxLeft, 0f)
                        offsetY = (offsetY + dragAmount.y / density.density).coerceIn(0f, maxDown)
                        prefs.edit()
                            .putFloat("game_menu_x_dp", offsetX)
                            .putFloat("game_menu_y_dp", offsetY)
                            .apply()
                    }
                )
            }
            .clickable(onClick = onClick),
        contentAlignment = Alignment.Center
    ) {
        Icon(
            imageVector = Icons.Outlined.Menu,
            contentDescription = "Открыть меню",
            tint = Color.White,
            modifier = Modifier.size(22.dp)
        )
    }
}
'''
write(button_rel, button)

# E. Keep each finger's press independent. detectTapGestures/onPress cancels a held macro or
# toggle when another pointer enters; this waits for the exact pointer id that began the press.
overlay_rel = JAVA + "/ui/control/ControlOverlay.kt"
overlay = read(overlay_rel)
for old, new in [
    ("import androidx.compose.ui.input.pointer.PointerEventPass\n",
     "import androidx.compose.ui.input.pointer.PointerEventPass\nimport androidx.compose.ui.input.pointer.AwaitPointerEventScope\nimport androidx.compose.ui.input.pointer.PointerId\n"),
    ("import kotlin.math.roundToInt\n",
     "import kotlin.math.roundToInt\n"),
]:
    if new not in overlay:
        overlay = once(overlay, old, new, "multi-touch imports")
helper = '''\nprivate suspend fun AwaitPointerEventScope.awaitSpecificPointerRelease(pointerId: PointerId) {
    while (true) {
        val event = awaitPointerEvent()
        val change = event.changes.firstOrNull { it.id == pointerId } ?: continue
        change.consume()
        if (!change.pressed) return
    }
}
\n'''
if "awaitSpecificPointerRelease(pointerId: PointerId)" not in overlay:
    overlay = once(overlay, "@Composable\nfun GameControlsLayer(\n", helper + "@Composable\nfun GameControlsLayer(\n", "pointer-specific release helper")
fn_start = overlay.index("fun CustomVirtualButton(")
fn_end = overlay.find("\n/**", fn_start + 10)
if fn_end < 0:
    fn_end = len(overlay)
fn = overlay[fn_start:fn_end]
fn = once(
    fn,
    "detectTapGestures(\n                    onPress = {",
    "awaitEachGesture {\n                    val down = awaitFirstDown(requireUnconsumed = false)\n                    down.consume()",
    "allow a second finger during held macro/toggle input"
)
if "tryAwaitRelease()" not in fn:
    raise SystemExit("CustomVirtualButton did not contain the expected press-release handlers.")
fn = fn.replace(
    "tryAwaitRelease()",
    """while (true) {
                                            val releaseEvent = awaitPointerEvent()
                                            val releaseChange = releaseEvent.changes.firstOrNull { it.id == down.id } ?: continue
                                            releaseChange.consume()
                                            if (!releaseChange.pressed) break
                                        }"""
)
fn = once(
    fn,
    "\n                )\n            }\n        }\n    )\n}",
    "\n            }\n        }\n    )\n}",
    "close pointer-specific awaitEachGesture block"
)
overlay = overlay[:fn_start] + fn + overlay[fn_end:]
write(overlay_rel, overlay)

# F. Fill the complete touch button with the selected image (crop/stretch to the button bounds),
# and use Movie-backed frames for GIFs. The GIF loop is scoped to the composable lifecycle.
skin_rel = JAVA + "/ui/control/ControlSkin.kt"
skin = read(skin_rel)
# Replace only the helper imports and decoder region installed by patch 0.9.3.
helper_start = skin.find("private val CONTROL_IMAGE_FILE")
helper_end = skin.find("private fun Color.faded", helper_start)
if helper_start < 0 or helper_end < 0:
    raise SystemExit("ControlSkin image helper region is missing.")
helper_code = r'''private val CONTROL_IMAGE_FILE = Regex("""btn_[A-Za-z0-9_-]{1,48}\.(?:png|gif)""")

fun decodeControlButtonImage(context: Context, fileName: String): ImageBitmap? {
    if (!CONTROL_IMAGE_FILE.matches(fileName)) return null
    val file = File(File(context.filesDir, "bl-control-images"), fileName)
    if (!file.isFile || file.length() !in 1L..4_194_304L) return null
    return runCatching {
        if (file.extension.equals("gif", true)) {
            val movie = Movie.decodeFile(file.absolutePath) ?: return@runCatching null
            val bitmap = Bitmap.createBitmap(
                movie.width().coerceIn(1, 512),
                movie.height().coerceIn(1, 512),
                Bitmap.Config.ARGB_8888
            )
            val canvas = AndroidCanvas(bitmap)
            movie.setTime(0)
            canvas.save()
            canvas.scale(bitmap.width.toFloat() / movie.width(), bitmap.height.toFloat() / movie.height())
            movie.draw(canvas, 0f, 0f)
            canvas.restore()
            bitmap.asImageBitmap()
        } else {
            BitmapFactory.decodeFile(file.absolutePath)?.asImageBitmap()
        }
    }.getOrNull()
}

@Composable
fun rememberControlButtonImage(fileName: String): ImageBitmap? {
    val context = LocalContext.current
    var image by remember(fileName) { mutableStateOf<ImageBitmap?>(null) }
    var frameTick by remember(fileName) { mutableIntStateOf(0) }

    LaunchedEffect(fileName) {
        image = null
        if (fileName.isBlank()) return@LaunchedEffect
        if (fileName.endsWith(".gif", ignoreCase = true)) {
            val bytes = withContext(Dispatchers.IO) {
                val file = File(File(context.filesDir, "bl-control-images"), fileName)
                file.takeIf { CONTROL_IMAGE_FILE.matches(fileName) && it.isFile && it.length() in 1L..4_194_304L }
                    ?.readBytes()
            } ?: return@LaunchedEffect
            val movie = withContext(Dispatchers.Default) { Movie.decodeByteArray(bytes, 0, bytes.size) }
                ?: return@LaunchedEffect
            val scale = minOf(1f, 512f / maxOf(movie.width(), movie.height()).toFloat())
            val width = (movie.width() * scale).toInt().coerceAtLeast(1)
            val height = (movie.height() * scale).toInt().coerceAtLeast(1)
            val bitmap = Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888)
            val canvas = AndroidCanvas(bitmap)
            val imageBitmap = bitmap.asImageBitmap()
            val duration = movie.duration().coerceAtLeast(100)
            val startedAt = SystemClock.uptimeMillis()
            image = imageBitmap
            while (isActive) {
                canvas.drawColor(AndroidColor.TRANSPARENT, PorterDuff.Mode.CLEAR)
                movie.setTime(((SystemClock.uptimeMillis() - startedAt) % duration).toInt())
                canvas.save()
                canvas.scale(width.toFloat() / movie.width(), height.toFloat() / movie.height())
                movie.draw(canvas, 0f, 0f)
                canvas.restore()
                frameTick++
                delay(84L)
            }
        } else {
            image = withContext(Dispatchers.IO) { decodeControlButtonImage(context, fileName) }
        }
    }
    val tick = frameTick
    return remember(image, tick) { image }
}
'''
# Add missing imports idempotently. Compare complete import lines, not substrings:
# "import android.graphics.BitmapFactory" must not suppress "import android.graphics.Bitmap".
existing_imports = {line.strip() for line in skin.splitlines() if line.startswith("import ")}
import_pairs = [
    ("import android.graphics.Paint\n", "import android.graphics.Bitmap\nimport android.graphics.BitmapFactory\nimport android.graphics.Canvas as AndroidCanvas\nimport android.graphics.Movie\nimport android.graphics.Paint\nimport android.graphics.PorterDuff\nimport android.graphics.Color as AndroidColor\nimport android.os.SystemClock\n"),
    ("import androidx.compose.runtime.Immutable\n", "import androidx.compose.runtime.Composable\nimport androidx.compose.runtime.Immutable\nimport androidx.compose.runtime.LaunchedEffect\nimport androidx.compose.runtime.getValue\nimport androidx.compose.runtime.mutableIntStateOf\nimport androidx.compose.runtime.mutableStateOf\nimport androidx.compose.runtime.remember\nimport androidx.compose.runtime.setValue\n"),
    ("import androidx.compose.ui.graphics.Color\n", "import androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.graphics.ImageBitmap\nimport androidx.compose.ui.graphics.asImageBitmap\nimport androidx.compose.ui.platform.LocalContext\n"),
    ("import kotlin.math.sin\n", "import kotlin.math.sin\nimport kotlinx.coroutines.Dispatchers\nimport kotlinx.coroutines.delay\nimport kotlinx.coroutines.isActive\nimport kotlinx.coroutines.withContext\nimport java.io.File\n"),
]
for old, new in import_pairs:
    for import_line in new.splitlines():
        if import_line.startswith("import ") and import_line not in existing_imports:
            anchor = old.splitlines()[0]
            if anchor not in skin:
                raise SystemExit("ControlSkin import anchor missing: " + anchor)
            skin = skin.replace(anchor, import_line + "\n" + anchor, 1)
            existing_imports.add(import_line)
# The 0.9.3 patch already introduced several of these imports. Remove duplicate
# import declarations instead of duplicating an entire partially-present import block.
seen_imports = set()
deduped_lines = []
for line in skin.splitlines():
    if line.startswith("import "):
        if line in seen_imports:
            continue
        seen_imports.add(line)
    deduped_lines.append(line)
skin = "\n".join(deduped_lines) + "\n"
helper_start = skin.find("private val CONTROL_IMAGE_FILE")
helper_end = skin.find("private fun Color.faded", helper_start)
if helper_start < 0 or helper_end < 0:
    raise SystemExit("ControlSkin helper boundaries changed during import normalization.")
skin = skin[:helper_start] + helper_code + "\n" + skin[helper_end:]

# Change the custom image renderer from contain/letterbox to full button fill, clipped to its rounded bounds.
old_fit = '''    val imageRect = Rect(inset, inset, right, bottom)
    val imagePath = Path().apply { addRoundRect(RoundRect(imageRect, CornerRadius((radius - inset).coerceAtLeast(0f)))) }
    val availableWidth = (right - inset).coerceAtLeast(1f)
    val availableHeight = (bottom - inset).coerceAtLeast(1f)
    val fit = min(availableWidth / image.width.toFloat(), availableHeight / image.height.toFloat())
    val imageWidth = (image.width * fit).roundToInt().coerceAtLeast(1)
    val imageHeight = (image.height * fit).roundToInt().coerceAtLeast(1)
    val imageLeft = ((size.width - imageWidth) / 2f).roundToInt()
    val imageTop = ((size.height - imageHeight) / 2f).roundToInt()
    clipPath(imagePath) {
        drawImage(
            image = image,
            srcOffset = IntOffset.Zero,
            srcSize = IntSize(image.width, image.height),
            dstOffset = IntOffset(imageLeft, imageTop),
            dstSize = IntSize(imageWidth, imageHeight),
            alpha = spec.fade.coerceIn(0f, 1f)
        )'''
new_fit = '''    val imageRect = Rect(0f, 0f, size.width, size.height)
    val imagePath = Path().apply { addRoundRect(RoundRect(imageRect, CornerRadius(radius.coerceAtLeast(0f)))) }
    clipPath(imagePath) {
        drawImage(
            image = image,
            srcOffset = IntOffset.Zero,
            srcSize = IntSize(image.width, image.height),
            dstOffset = IntOffset.Zero,
            dstSize = IntSize(size.width.toInt().coerceAtLeast(1), size.height.toInt().coerceAtLeast(1)),
            alpha = spec.fade.coerceIn(0f, 1f)
        )'''
skin = once(skin, old_fit, new_fit, "stretch selected button art to full button bounds")

# Remove old amber/yellow accents from controls. BOUNTY uses restrained black/white glass.
skin = skin.replace("Color(0xFFFFD60A)", "Color.White")
skin = skin.replace("Color(0xFFFFE566)", "Color(0xFFE9EDF2)")
skin = skin.replace("0xFFFFD60A.toInt()", "Color.White.toArgb()")
write(skin_rel, skin)

# Update JSON filename validation to permit GIFs as well as PNGs.
layout_rel = JAVA + "/core/controls/ControlLayoutIO.kt"
layout = read(layout_rel)
layout = layout.replace(r'btn_[A-Za-z0-9_-]{1,48}\\.png', r'btn_[A-Za-z0-9_-]{1,48}\\.(?:png|gif)')
write(layout_rel, layout)

# Add a GIF-preserving branch to the existing gallery upload while keeping PNG resizing.
editor_rel = JAVA + "/ui/screens/CustomGuiEditorScreen.kt"
editor = read(editor_rel)
if "android.graphics.Movie" not in editor:
    editor = once(editor, "import android.graphics.BitmapFactory\n",
                  "import android.graphics.BitmapFactory\nimport android.graphics.Movie\n",
                  "GIF gallery validation import")
if "val isGif = context.contentResolver.getType(uri)" not in editor:
    nonce_at = editor.find("                val imageNonce = UUID.randomUUID()")
    saved_at = editor.find("                val saved = withContext(Dispatchers.IO)", nonce_at)
    saved_end = editor.find("\n                if (saved) {", saved_at)
    if nonce_at < 0 or saved_at < 0 or saved_end < 0:
        raise SystemExit("Could not locate the existing custom button gallery upload.")
    old_saved = editor[saved_at:saved_end]
    open_run = old_saved.find("runCatching {")
    close_run = old_saved.rfind("}.getOrDefault(false)")
    if open_run < 0 or close_run < 0:
        raise SystemExit("Could not safely preserve the existing PNG image path.")
    png_logic = old_saved[open_run + len("runCatching {"):close_run]
    png_logic = textwrap.dedent(png_logic).strip("\n")
    png_logic = textwrap.indent(png_logic, "                        ")
    new_block = '''                val mime = context.contentResolver.getType(uri).orEmpty().lowercase()
                val isGif = mime == "image/gif" || uri.toString().substringBefore('?').endsWith(".gif", true)
                val fileName = "btn_" + safeId + "_" + imageNonce + if (isGif) ".gif" else ".png"
                val saved = withContext(Dispatchers.IO) {
                    runCatching {
                        if (isGif) {
                            val bytes = context.contentResolver.openInputStream(uri)?.use { it.readBytes() }
                                ?: return@runCatching false
                            if (bytes.size !in 1..4_194_304) return@runCatching false
                            if (Movie.decodeByteArray(bytes, 0, bytes.size) == null) return@runCatching false
                            val directory = File(context.filesDir, "bl-control-images")
                            if (!directory.exists() && !directory.mkdirs()) return@runCatching false
                            File(directory, fileName).outputStream().use { it.write(bytes) }
                            true
                        } else {
''' + png_logic + '''
                        }
                    }.getOrDefault(false)
                }'''
    prefix = editor[nonce_at:saved_at]
    # The upstream gallery already declares fileName between imageNonce and saved.
    # Remove that declaration because the GIF-aware block below chooses the extension.
    prefix = re.sub(
        r'(?m)^[ \t]*val fileName = "btn_" \+ safeId \+ "_" \+ imageNonce[^\r\n]*\r?\n',
        "",
        prefix
    )
    editor = editor[:nonce_at] + prefix + new_block + editor[saved_end:]
# Clean old PNG/GIF image files only when no other button references them.
editor = editor.replace(r'btn_[A-Za-z0-9_-]{1,48}\\.png', r'btn_[A-Za-z0-9_-]{1,48}\\.(?:png|gif)')
write(editor_rel, editor)

# G. Accept normal 64x64 skin PNGs OR convert a selected ordinary photo into a valid block-skin.
skin_utils_rel = JAVA + "/core/skin/SkinUtils.kt"
skin_utils = read(skin_utils_rel)
photo_converter = r'''
    /**
     * Convert an ordinary photo into a valid classic 64x64 Minecraft skin.
     * The photo is center-cropped to an 8x8 face texture; the rest of the skin is a clean
     * blocky outfit. This is intentionally a stylized pixel skin, not a photorealistic 3D scan.
     */
    suspend fun importPhotoAsSkinFromUri(context: Context, accountId: String, uri: Uri): Result<File> =
        withContext(Dispatchers.IO) {
            runCatching {
                val photo = context.contentResolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it) }
                    ?: throw IOException("Не удалось открыть выбранное изображение.")
                val skin = Bitmap.createBitmap(64, 64, Bitmap.Config.ARGB_8888)
                try {
                    val side = minOf(photo.width, photo.height).coerceAtLeast(1)
                    val left = (photo.width - side) / 2
                    val top = (photo.height - side) / 2
                    val face = Bitmap.createBitmap(8, 8, Bitmap.Config.ARGB_8888)
                    try {
                        Canvas(face).drawBitmap(
                            photo,
                            Rect(left, top, left + side, top + side),
                            Rect(0, 0, 8, 8),
                            Paint(Paint.FILTER_BITMAP_FLAG)
                        )
                        val canvas = Canvas(skin)
                        val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply { style = Paint.Style.FILL }
                        val eye = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.rgb(32, 28, 28) }
                        val hair = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.rgb(43, 35, 38) }
                        val clothes = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.rgb(32, 36, 44) }
                        val trim = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.rgb(205, 211, 220) }
                        val skinTone = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = face.getPixel(4, 5) }
                        fun fill(x1: Int, y1: Int, x2: Int, y2: Int, brush: Paint) {
                            canvas.drawRect(x1.toFloat(), y1.toFloat(), x2.toFloat(), y2.toFloat(), brush)
                        }
                        // Head base and photo face on the front UV; brown hair fills the top and sides.
                        fill(0, 0, 32, 16, skinTone)
                        fill(8, 0, 16, 8, hair)
                        fill(0, 8, 8, 16, hair)
                        fill(16, 8, 24, 16, hair)
                        fill(24, 8, 32, 16, hair)
                        canvas.drawBitmap(face, null, Rect(8, 8, 16, 16), Paint(Paint.FILTER_BITMAP_FLAG))
                        // Simple dark pixel eyes and a small mouth so the face reads clearly at game scale.
                        canvas.drawRect(10f, 11f, 12f, 12f, eye)
                        canvas.drawRect(13f, 11f, 15f, 12f, eye)
                        // Torso (front/back/sides) and collar.
                        fill(16, 16, 40, 32, clothes)
                        fill(20, 20, 28, 32, clothes)
                        fill(20, 16, 28, 20, trim)
                        fill(40, 16, 56, 32, clothes)
                        fill(32, 16, 48, 32, clothes)
                        fill(16, 32, 40, 48, clothes)
                        // Arms and legs: neutral dark outfit with light cuffs/boots.
                        fill(40, 32, 56, 48, skinTone)
                        fill(48, 48, 64, 64, clothes)
                        fill(0, 16, 16, 32, clothes)
                        fill(0, 32, 16, 48, clothes)
                        fill(0, 48, 16, 64, clothes)
                        fill(16, 48, 32, 64, clothes)
                        fill(32, 48, 48, 64, clothes)
                        fill(44, 44, 48, 48, trim)
                    } finally {
                        face.recycle()
                    }
                    val targetFile = getSkinFileForAccount(context, accountId)
                    FileOutputStream(targetFile).use { output ->
                        if (!skin.compress(Bitmap.CompressFormat.PNG, 100, output)) {
                            throw IOException("Не удалось сохранить Minecraft-скин.")
                        }
                    }
                    invalidateHeadCache(accountId)
                    targetFile
                } finally {
                    photo.recycle()
                    skin.recycle()
                }
            }
        }

'''
if "importPhotoAsSkinFromUri" not in skin_utils:
    skin_utils = once(skin_utils, "    suspend fun importCapeFromUri(context: Context, accountId: String, uri: Uri): Result<File> =",
                      photo_converter + "    suspend fun importCapeFromUri(context: Context, accountId: String, uri: Uri) =",
                      "photo to Minecraft skin converter")
# minOf is Kotlin stdlib; all graphics/IO imports already exist in SkinUtils.
write(skin_utils_rel, skin_utils)

wardrobe_rel = JAVA + "/ui/dialogs/NuxWardrobeDialog.kt"
wardrobe = read(wardrobe_rel)
normal_import = "SkinUtils.importSkinFromUri(context, account.id, uri).fold("
if normal_import in wardrobe:
    wardrobe = once(
        wardrobe,
        normal_import,
        """val directSkinImport = SkinUtils.importSkinFromUri(context, account.id, uri)
                            val finalSkinImport = if (directSkinImport.isSuccess) directSkinImport
                                else SkinUtils.importPhotoAsSkinFromUri(context, account.id, uri)
                            finalSkinImport.fold(""",
        "use a regular skin or a photo fallback"
    )
wardrobe = wardrobe.replace('skinPickerLauncher.launch("image/png")', 'skinPickerLauncher.launch("image/*")')
wardrobe = wardrobe.replace('statusMessage = "Skin berhasil dimuat untuk pratinjau."', 'statusMessage = if (directSkinImport.isSuccess) "Скин загружен для предпросмотра." else "Фото преобразовано в пиксельный скин."')
write(wardrobe_rel, wardrobe)

# H. Update the tutorial copy to reflect the actual BOUNTY menus and controls.
launch_rel = JAVA + "/ui/screens/BLLaunchExperience.kt"
launch = read(launch_rel)
guide_start = launch.find("        listOf(\n", launch.find("fun BLGuideDialog"))
guide_end = launch.find("\n        )\n    }", guide_start)
if guide_start < 0 or guide_end < 0:
    raise SystemExit("Could not locate BOUNTY first-run tutorial pages.")
guide_pages = '''        listOf(
            GuidePage("BOUNTY CLIENT",
                "На главном экране выбери установленную сборку и нажми «Играть». Кнопка с тремя полосками открывает все разделы клиента; пункт «Главная» скрыт только на самой главной.", "01 / 06"),
            GuidePage("АККАУНТЫ И СКИН",
                "В разделе «Аккаунты» добавь Microsoft или локальный профиль. В настройках скина можно выбрать готовый PNG 64×64 или обычную фотографию — клиент преобразует её в пиксельный Minecraft-скин.", "02 / 06"),
            GuidePage("ВЕРСИИ И ЗАГРУЗКА",
                "В разделе «Версии» создай сборку и выбери Minecraft и загрузчик. Нажми «Играть»: клиент скачает недостающие файлы и покажет ход загрузки. Установленные сборки можно выбрать на главной.", "03 / 06"),
            GuidePage("МОДЫ И СВОЙ КОНТЕНТ",
                "В разделе «Моды и текстурпаки» устанавливай только нужные дополнения для выбранной сборки. Свои файлы можно импортировать вручную; неиспользуемые пакеты не устанавливаются автоматически.", "04 / 06"),
            GuidePage("УПРАВЛЕНИЕ: 2, 3 ИЛИ 4 ПАЛЬЦА",
                "Выбери раскладку в разделе «Управление», затем перемещай кнопки и меняй размер. На кнопку можно поставить изображение или GIF. В игре обычное касание открывает меню, а долгое нажатие с перетаскиванием меняет его место.", "05 / 06"),
            GuidePage("FPS И РАСТЯГ",
                "В разделе FPS выбери «Производительность», «Баланс» или HD. Профиль применяется к настоящим настройкам Minecraft и синхронизируется обратно после игры. Ширину и высоту Stretch можно менять также из игрового меню → «Экран».", "06 / 06")
        )'''
launch = launch[:guide_start] + guide_pages + launch[guide_end + len("\n        )"):]
launch = launch.replace("Text(\"Настрой BL-Client под себя\"", "Text(\"Настрой BOUNTY CLIENT под себя\"")
write(launch_rel, launch)

# I. Old forced texture-pack payload and launch gate are removed above.

# J. Validate the main integration points before Gradle.
for rel, required in [
    (game_rel, ["BLGraphicsPrefs.applyToOptions", "BLGraphicsPrefs.readOptions"]),
    (fps_rel, ["LaunchedEffect(instance?.id)", "BLGraphicsPrefs.readOptions"]),
    (overlay_rel, ["val releaseEvent = awaitPointerEvent()", "releaseChange.pressed", "awaitEachGesture"]),
    (skin_rel, ["Movie.decodeByteArray", "rememberControlButtonImage", "dstSize = IntSize(size.width.toInt()"]),
    (button_rel, ["detectDragGesturesAfterLongPress", "game_menu_x_dp"]),
    (wardrobe_rel, ["importPhotoAsSkinFromUri", 'skinPickerLauncher.launch("image/*")']),
    (launch_rel, ["BOUNTY CLIENT", "УПРАВЛЕНИЕ: 2, 3 ИЛИ 4 ПАЛЬЦА", "FPS И РАСТЯГ"])
]:
    value = read(rel) if not rel.startswith("src/") and (APP / rel).is_file() else (APP / rel).read_text(encoding="utf-8")
    for token in required:
        if token not in value:
            raise SystemExit("BOUNTY integration check failed in " + rel + ": " + token)

print("BOUNTY CLIENT 1.0.21: Minecraft graphics sync, independent multi-touch, draggable in-game menu, PNG/GIF controls, photo-to-skin import, tutorial refresh, and duplicate About/auto-pack removal applied.")
