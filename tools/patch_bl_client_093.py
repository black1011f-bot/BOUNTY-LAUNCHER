#!/usr/bin/env python3
"""BL-Client 0.9.3 — keyboard labels, custom gallery images, mobile onboarding and shared loading art."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party" / "AmberLauncher" / "app"

def read(rel):
    path = APP / rel
    if not path.is_file():
        raise SystemExit("BL-Client 0.9.3: missing source " + rel)
    return path.read_text(encoding="utf-8")

def write(rel, source):
    (APP / rel).write_text(source, encoding="utf-8")

def once(source, old, new, label):
    n = source.count(old)
    if n == 0 and new in source:
        return source
    if n != 1:
        raise SystemExit(label + ": expected one anchor, found " + str(n))
    return source.replace(old, new, 1)

def region(source, start, end, replacement, label):
    a = source.find(start)
    b = source.find(end, a + len(start)) if a >= 0 else -1
    if a < 0 or b < 0 or b <= a:
        raise SystemExit(label + ": source region not found")
    return source[:a] + replacement.rstrip() + "\n\n" + source[b:]

# 1. Add an app-private image filename to each virtual button and keep it in layout exports.
rel = "src/main/java/com/israadev/nuxlauncher/core/controls/models/CustomControlButton.kt"
s = read(rel)
s = once(
    s,
    '    val scrollDirection: String = ""\n)',
    '    val scrollDirection: String = "",\n    // App-private image filename chosen from the gallery; blank means show the keyboard label.\n    val customImageFile: String = ""\n)',
    "button image model"
)
write(rel, s)

rel = "src/main/java/com/israadev/nuxlauncher/core/controls/ControlLayoutIO.kt"
s = read(rel)
s = once(s, "    private const val MAX_ICON = 24\n",
         "    private const val MAX_ICON = 24\n    private const val MAX_IMAGE_FILE = 64\n", "image filename limit")
s = once(
    s,
    '        o.addProperty("icon", b.icon)\n',
    '        o.addProperty("icon", b.icon)\n        if (b.customImageFile.isNotBlank()) o.addProperty("customImageFile", b.customImageFile)\n',
    "export custom image filename"
)
s = once(
    s,
    '            icon = o.str("icon", d.icon, MAX_ICON),\n',
    '''            icon = "", // BOUNTY CLIENT renders readable key labels instead of pictograms.
            customImageFile = if (plain && !isLabel) {
                o.str("customImageFile", "", MAX_IMAGE_FILE).takeIf {
                    it.matches(Regex("btn_[A-Za-z0-9_-]{1,48}\\\\.png"))
                } ?: ""
            } else "",
''',
    "import custom image filename"
)
write(rel, s)

# 2. Render HUD controls as names/keyboard labels. A custom gallery image replaces only the label.
rel = "src/main/java/com/israadev/nuxlauncher/ui/control/ControlSkin.kt"
s = read(rel)
for old, new, label in [
    ("import android.graphics.Paint\n",
     "import android.content.Context\nimport android.graphics.BitmapFactory\nimport android.graphics.Paint\n", "image context imports"),
    ("import androidx.compose.runtime.Immutable\n",
     "import androidx.compose.runtime.Composable\nimport androidx.compose.runtime.Immutable\nimport androidx.compose.runtime.produceState\nimport androidx.compose.runtime.getValue\n", "image compose imports"),
    ("import androidx.compose.ui.geometry.Offset\n",
     "import androidx.compose.ui.geometry.Offset\nimport androidx.compose.ui.geometry.Rect\n", "image clipping geometry"),
    ("import androidx.compose.ui.graphics.Color\n",
     "import androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.graphics.ImageBitmap\nimport androidx.compose.ui.graphics.asImageBitmap\n", "image bitmap imports"),
    ("import androidx.compose.ui.graphics.drawscope.DrawScope\n",
     "import androidx.compose.ui.graphics.drawscope.DrawScope\nimport androidx.compose.ui.graphics.drawscope.clipPath\n", "image clipping import"),
    ("import androidx.compose.ui.unit.dp\n",
     "import androidx.compose.ui.unit.IntOffset\nimport androidx.compose.ui.unit.IntSize\nimport androidx.compose.ui.unit.dp\n", "image drawing size imports"),
    ("import com.israadev.nuxlauncher.core.controls.ControlLook\n",
     "import androidx.compose.ui.platform.LocalContext\nimport com.israadev.nuxlauncher.core.controls.ControlLook\n", "image local context import"),
    ("import kotlin.math.sin\n",
     "import kotlin.math.sin\nimport kotlinx.coroutines.Dispatchers\nimport kotlinx.coroutines.withContext\nimport java.io.File\n", "image disk io imports")
]:
    s = once(s, old, new, label)

helpers = r'''
private val CONTROL_IMAGE_FILE = Regex("""btn_[A-Za-z0-9_-]{1,48}\.png""")

/** Read only a validated app-private filename. Called from Dispatchers.IO. */
fun decodeControlButtonImage(context: Context, fileName: String): ImageBitmap? {
    if (!CONTROL_IMAGE_FILE.matches(fileName)) return null
    val file = File(File(context.filesDir, "bl-control-images"), fileName)
    if (!file.isFile || file.length() !in 1L..4_194_304L) return null
    return runCatching { BitmapFactory.decodeFile(file.absolutePath)?.asImageBitmap() }.getOrNull()
}

/** Load a custom image outside the UI thread and cache it by its stable private filename. */
@Composable
fun rememberControlButtonImage(fileName: String): ImageBitmap? {
    val context = LocalContext.current
    val image by produceState<ImageBitmap?>(initialValue = null, key1 = fileName) {
        value = if (fileName.isBlank()) null
        else withContext(Dispatchers.IO) { decodeControlButtonImage(context, fileName) }
    }
    return image
}
'''
s = once(s, "private fun Color.faded(f: Float)", helpers + "\nprivate fun Color.faded(f: Float)", "custom image decoding helpers")

old_icon = '''    val icon = iconOverride ?: when {
        // Tombol menu = pil dua bagian: gerigi (buka menu) di kiri, mata (sembunyikan UI) di kanan.
        b.isMenuPill() -> PILL_ICON
        // Nama ikon yang tidak dikenal (mis. dari layout orang lain) jatuh ke nama tombol, bukan kosong.
        b.icon in ControlLook.ICONS_ALL -> b.icon
        b.isSystem -> when (b.systemAction) {
            "KEYBOARD" -> "keyboard"
            "HIDE_GUI" -> "eye"
            // "CLOSE" adalah nama lama tombol keluar; sekarang tombol ini hanya membuka menu.
            "CLOSE", "MENU" -> "gear"
            else -> ""
        }
        else -> ""
    }'''
s = once(s, old_icon,
         '''    // Use standard key labels (W/A/S/D, SPACE, E, ESC, etc.) instead of pictograms.
    // The split menu pill uses text labels but keeps its two independent touch actions.
    val icon = if (b.isMenuPill()) PILL_ICON else ""''',
         "remove HUD pictogram mapping")
s = once(
    s,
    "fun DrawScope.drawControlButton(spec: SkinSpec, pressed: Boolean, selected: Boolean = false, pressedSide: Int = 0) {",
    "fun DrawScope.drawControlButton(spec: SkinSpec, pressed: Boolean, selected: Boolean = false, pressedSide: Int = 0, customImage: ImageBitmap? = null) {",
    "custom image draw parameter"
)
draw_anchor = """    drawButtonBase(spec, pressed, selected)

    val w = size.width"""
if s.count(draw_anchor) < 1:
    raise SystemExit("draw custom image in control: anchor not found")
s = s.replace(
    draw_anchor,
    """    drawButtonBase(spec, pressed, selected)
    if (customImage != null && !spec.system) {
        drawCustomButtonImage(spec, customImage, pressed, selected)
        return
    }

    val w = size.width""",
    1
)
custom_draw = r'''
private fun DrawScope.drawCustomButtonImage(
    spec: SkinSpec,
    image: ImageBitmap,
    pressed: Boolean,
    selected: Boolean
) {
    val inset = 2.dp.toPx()
    val right = (size.width - inset).coerceAtLeast(inset + 1f)
    val bottom = (size.height - inset).coerceAtLeast(inset + 1f)
    val radius = min(spec.cornerDp.dp.toPx(), min(size.width, size.height) / 2f)
    val imageRect = Rect(inset, inset, right, bottom)
    val imagePath = Path().apply { addRoundRect(RoundRect(imageRect, CornerRadius((radius - inset).coerceAtLeast(0f)))) }
    clipPath(imagePath) {
        drawImage(
            image = image,
            srcOffset = IntOffset.Zero,
            srcSize = IntSize(image.width, image.height),
            dstOffset = IntOffset(inset.toInt(), inset.toInt()),
            dstSize = IntSize((right - inset).toInt().coerceAtLeast(1), (bottom - inset).toInt().coerceAtLeast(1)),
            alpha = spec.fade.coerceIn(0f, 1f)
        )
        if (pressed) {
            drawRoundRect(
                color = Color.Black.copy(alpha = 0.24f),
                topLeft = Offset(inset, inset),
                size = androidx.compose.ui.geometry.Size(right - inset, bottom - inset),
                cornerRadius = CornerRadius((radius - inset).coerceAtLeast(0f))
            )
        }
    }
    drawRoundRect(
        color = Color.White.copy(alpha = if (pressed) 0.94f else 0.52f),
        topLeft = Offset(inset, inset),
        size = androidx.compose.ui.geometry.Size(right - inset, bottom - inset),
        cornerRadius = CornerRadius((radius - inset).coerceAtLeast(0f)),
        style = Stroke(width = if (selected) 2.dp.toPx() else 1.dp.toPx())
    )
}
'''
s = once(s, "\n/**\n * Pil menu: kapsul kaca gelap tipis", "\n" + custom_draw + "\n/**\n * Pil menu: kapsul kaca gelap tipis", "custom image canvas helper")
new_menu_pill = r'''
fun DrawScope.drawControlPill(spec: SkinSpec, pressedSide: Int, selected: Boolean = false) {
    val w = size.width
    val h = size.height
    val k = spec.opacity
    val radius = min(spec.cornerDp.dp.toPx(), min(w, h) / 2f)
    val corner = CornerRadius(radius)
    val dim = if (spec.slash) 0.62f else 1f

    drawRoundRect(
        color = Color.Black.copy(alpha = 0.42f * (0.4f + 0.6f * k) * dim),
        cornerRadius = corner
    )
    val stroke = 1f.dp.toPx()
    drawRoundRect(
        color = Color.White.copy(alpha = 0.30f * dim),
        topLeft = Offset(stroke / 2f, stroke / 2f),
        size = Size(w - stroke, h - stroke),
        cornerRadius = CornerRadius(max(radius - stroke / 2f, 0f)),
        style = Stroke(width = stroke)
    )
    if (pressedSide == 1) {
        clipRect(left = 0f, top = 0f, right = w / 2f, bottom = h) {
            drawRoundRect(Color.White.copy(alpha = 0.18f), cornerRadius = corner)
        }
    } else if (pressedSide == 2) {
        clipRect(left = w / 2f, top = 0f, right = w, bottom = h) {
            drawRoundRect(Color.White.copy(alpha = 0.18f), cornerRadius = corner)
        }
    }
    drawLine(
        color = Color.White.copy(alpha = 0.26f * dim),
        start = Offset(w / 2f, h * 0.28f),
        end = Offset(w / 2f, h * 0.72f),
        strokeWidth = 1f.dp.toPx()
    )
    val rest = Color.White.copy(alpha = (0.72f + 0.22f * k) * dim)
    drawControlLabel("MENU", w * 0.25f, h / 2f, w * 0.46f, h, if (pressedSide == 1) Color.White else rest)
    drawControlLabel("HUD", w * 0.75f, h / 2f, w * 0.46f, h, if (pressedSide == 2) Color.White else rest)

    if (selected) {
        drawRoundRect(
            color = Color.White,
            topLeft = Offset(stroke / 2f, stroke / 2f),
            size = Size(w - stroke, h - stroke),
            cornerRadius = CornerRadius(max(radius - stroke / 2f, 0f)),
            style = Stroke(width = 1.8f.dp.toPx())
        )
    }
}
'''
s = region(s, "fun DrawScope.drawControlPill(", "/** Widget gulir hotbar", new_menu_pill, "replace complete text-only menu pill renderer")
s = once(
    s,
    '''fun DrawScope.drawControlScroll(spec: SkinSpec, pressed: Boolean, selected: Boolean = false) {
    drawButtonBase(spec, pressed, selected)

    val w = size.width
    val h = size.height
    val glyph = spec.shownGlyph(if (pressed) spec.pressedGlyph() else spec.idleGlyph())
    if (glyph.alpha <= 0f) return
    val s = min(w * 0.56f, h * 0.24f)
    drawControlIcon("chev_up", w / 2f, h * 0.22f, s, glyph)
    drawControlIcon("chev_down", w / 2f, h * 0.78f, s, glyph)
    if (spec.label.isNotEmpty()) {
        drawControlLabel(spec.label.take(6), w / 2f, h / 2f, w * 0.80f, h * 0.5f, glyph.copy(alpha = glyph.alpha * 0.75f))
    }
}''',
    '''fun DrawScope.drawControlScroll(
    spec: SkinSpec,
    pressed: Boolean,
    selected: Boolean = false,
    customImage: ImageBitmap? = null
) {
    drawControlButton(spec, pressed, selected, customImage = customImage)
}''',
    "remove hotbar arrows"
)
# The optional joystick also uses keyboard letters rather than decorative arrows.
s = once(
    s,
    """    // Four small direction markers replace the old heavy arrows around the joystick.
    val markerRadius = max(radius * 0.035f, 1.2f.dp.toPx())
    val markerDistance = radius * 0.79f
    val markerColor = Color.White.copy(alpha = (if (touching) 0.72f else 0.34f) * fade)
    drawCircle(markerColor, markerRadius, Offset(center.x, center.y - markerDistance))
    drawCircle(markerColor, markerRadius, Offset(center.x + markerDistance, center.y))
    drawCircle(markerColor, markerRadius, Offset(center.x, center.y + markerDistance))
    drawCircle(markerColor, markerRadius, Offset(center.x - markerDistance, center.y))""",
    """    // Letter labels make the optional joystick match the keyboard-style WASD layout.
    val directionTone = Color.White.copy(alpha = (if (touching) 0.92f else 0.62f) * fade)
    val directionSize = radius * 0.34f
    drawControlLabel("W", center.x, center.y - radius * 0.78f, directionSize, directionSize, directionTone)
    drawControlLabel("D", center.x + radius * 0.78f, center.y, directionSize, directionSize, directionTone)
    drawControlLabel("S", center.x, center.y + radius * 0.78f, directionSize, directionSize, directionTone)
    drawControlLabel("A", center.x - radius * 0.78f, center.y, directionSize, directionSize, directionTone)""",
    "joystick WASD letters"
)
s = s.replace(
    'drawControlIcon("chev_up", knobCenter.x, knobCenter.y - glyphSize * 0.16f, glyphSize, ControlSkin.Ink)\n        drawControlIcon("chev_up", knobCenter.x, knobCenter.y + glyphSize * 0.16f, glyphSize, ControlSkin.Ink)',
    'drawControlLabel("CTRL", knobCenter.x, knobCenter.y, knobRadius * 1.8f, knobRadius, ControlSkin.Ink)'
)

write(rel, s)

# 3. Attach the decoded image to all normal, macro and scroll controls while preserving touch actions.
rel = "src/main/java/com/israadev/nuxlauncher/ui/control/ControlOverlay.kt"
s = read(rel)
a = s.find("fun CustomVirtualButton(")
b = s.find("\n@Composable\nfun CustomVirtualJoystick(", a + 1) if a >= 0 else -1
if a < 0 or b < 0:
    raise SystemExit("CustomVirtualButton region not found (start=" + str(a) + ", end=" + str(b) + ")")
part = s[a:b]
part = once(
    part,
    "    val spec = remember(button) { skinSpecFor(button) }\n",
    "    val spec = remember(button) { skinSpecFor(button) }\n    val customImage = rememberControlButtonImage(button.customImageFile)\n",
    "live HUD custom image state"
)
part = part.replace("drawControlButton(spec, false)", "drawControlButton(spec, false, customImage = customImage)")
part = part.replace("drawControlButton(spec, isPressed)", "drawControlButton(spec, isPressed, customImage = customImage)")
part = part.replace(
    "drawControlButton(spec, isPressed || (isSequence && MacroRegistry.isRunning(button.id)))",
    "drawControlButton(spec, isPressed || (isSequence && MacroRegistry.isRunning(button.id)), customImage = customImage)"
)
part = part.replace("drawControlScroll(spec, isPressed)", "drawControlScroll(spec, isPressed, customImage = customImage)")
s = s[:a] + part + s[b:]
menu_logo = """        Image(
            painter = painterResource(id = R.drawable.bl_client_icon),
            contentDescription = "BL-Client",
            contentScale = ContentScale.Crop,
            modifier = Modifier
                .align(Alignment.CenterStart)
                .padding(start = btn.heightDp.dp * 0.25f)
                .size(btn.heightDp.dp * 0.50f)
                .clip(RoundedCornerShape(8.dp))
        )"""
s = once(s, menu_logo, "", "remove menu-pill logo image in game HUD")
write(rel, s)

# 4. Rename the button editor's sections and replace stock icon selection with a gallery-photo control.
rel = "src/main/java/com/israadev/nuxlauncher/ui/screens/ControlButtonDialog.kt"
s = read(rel)
for old, new, label in [
    ("import androidx.compose.foundation.Canvas\n", "import androidx.compose.foundation.Canvas\nimport androidx.compose.foundation.Image\n", "button image preview import"),
    ("import androidx.compose.ui.graphics.Color\n", "import androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.layout.ContentScale\n", "button image content scale import"),
    ("import com.israadev.nuxlauncher.ui.control.drawControlIcon\n",
     "import com.israadev.nuxlauncher.ui.control.drawControlIcon\nimport com.israadev.nuxlauncher.ui.control.rememberControlButtonImage\n", "button image preview helper import")
]:
    s = once(s, old, new, label)
s = once(
    s,
    '''internal enum class ControlButtonTab(val label: String, val icon: ImageVector) {
    INFO("Общее", Icons.Outlined.Info),
    SIZE("Размер", Icons.Outlined.OpenInFull),
    STYLE("Стиль", Icons.Outlined.Palette),
    ACTION("Клавиши", Icons.Outlined.TouchApp),
    MACRO("Команды", Icons.Outlined.Bolt)
}''',
    '''internal enum class ControlButtonTab(val label: String, val icon: ImageVector) {
    INFO("ОБЩЕЕ", Icons.Outlined.Info),
    SIZE("РАЗМЕР", Icons.Outlined.OpenInFull),
    STYLE("ВИД", Icons.Outlined.Palette),
    ACTION("КЛАВИШИ", Icons.Outlined.TouchApp),
    MACRO("МАКРОС", Icons.Outlined.Bolt)
}''',
    "Russian button editor sections"
)
s = once(
    s,
    "    onPickKey: (String) -> Unit,\n    onOpenMacroBuilder: () -> Unit,",
    "    onPickKey: (String) -> Unit,\n    onPickImage: () -> Unit,\n    onOpenMacroBuilder: () -> Unit,",
    "gallery picker callback"
)
s = once(s, "ControlButtonTab.STYLE -> StyleTab(button, onUpdate)",
         "ControlButtonTab.STYLE -> StyleTab(button, onUpdate, onPickImage)", "style tab image callback")
s = once(s, "private fun StyleTab(button: CustomControlButton, onUpdate: ButtonUpdate) {",
         "private fun StyleTab(button: CustomControlButton, onUpdate: ButtonUpdate, onPickImage: () -> Unit) {",
         "style tab image picker signature")
s = once(
    s,
    """        ColorCard(button, onUpdate)
        if (!button.isJoystick && !button.isScroll) IconCard(button, onUpdate)""",
    """        ColorCard(button, onUpdate)
        if (!button.isJoystick) ButtonImageCard(button, onUpdate, onPickImage)""",
    "replace pictogram grid with personal image card"
)
image_card = r'''
/** A gallery photo replaces the text label for this one selected control. */
@Composable
private fun ButtonImageCard(
    button: CustomControlButton,
    onUpdate: ButtonUpdate,
    onPickImage: () -> Unit
) {
    val image = rememberControlButtonImage(button.customImageFile)
    SettingCard {
        SectionTitle("ФОТО НА КНОПКЕ")
        Note("Выбери изображение из галереи. Оно появится внутри этой кнопки вместо букв. Действие клавиши останется прежним.")
        if (image != null) {
            Image(
                bitmap = image,
                contentDescription = "Изображение кнопки",
                modifier = Modifier.fillMaxWidth().height(76.dp).clip(FieldShape),
                contentScale = ContentScale.Crop
            )
        } else {
            Box(
                modifier = Modifier.fillMaxWidth().height(54.dp).clip(FieldShape)
                    .background(FieldDark, FieldShape)
                    .border(1.dp, LineDark, FieldShape),
                contentAlignment = Alignment.Center
            ) {
                Text(
                    if (button.customImageFile.isBlank()) "БУКВЫ КЛАВИШИ" else "ИЗОБРАЖЕНИЕ ЗАГРУЖАЕТСЯ",
                    color = GoldSoft, fontSize = 11.sp, fontWeight = FontWeight.Bold
                )
            }
        }
        Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            StyleChoiceChip(
                if (button.customImageFile.isBlank()) "ВЫБРАТЬ ФОТО" else "ЗАМЕНИТЬ ФОТО",
                selected = false,
                onClick = onPickImage
            )
            if (button.customImageFile.isNotBlank()) {
                StyleChoiceChip("УБРАТЬ ФОТО", selected = false) {
                    onUpdate { it.copy(customImageFile = "") }
                }
            }
        }
    }
}
'''
s = once(s, "/** Jumlah kotak ikon per baris di pemilih ikon. */",
         image_card + "\n/** Jumlah kotak ikon per baris di pemilih ikon. */",
         "insert gallery photo card")
s = s.replace(
    'ControlButtonTab.INFO -> "Nama tombol dan kapan tombol ini muncul di layar."',
    'ControlButtonTab.INFO -> "Задай имя кнопки и выбери, когда она должна появляться."'
)
s = s.replace(
    'ControlButtonTab.SIZE -> "Atur seberapa besar tombol dan di mana letaknya di layar."',
    'ControlButtonTab.SIZE -> "Измени размер кнопки и перетащи её в нужное место."'
)
s = s.replace(
    'ControlButtonTab.STYLE -> "Atur tampilan tombol: seberapa jelas terlihat, warna, ikon, dan seberapa bulat sudutnya."',
    'ControlButtonTab.STYLE -> "Настрой прозрачность, форму, цвет или фотографию кнопки."'
)
s = s.replace(
    'ControlButtonTab.ACTION -> "Tentukan apa yang terjadi saat tombol ini ditekan."',
    'ControlButtonTab.ACTION -> "Выбери клавишу клавиатуры или действие мыши."'
)
write(rel, s)

# 5. Add a safe gallery picker to the existing full-screen control editor.
rel = "src/main/java/com/israadev/nuxlauncher/ui/screens/CustomGuiEditorScreen.kt"
s = read(rel)
for old, new, label in [
    ("package com.israadev.nuxlauncher.ui.screens\n",
     "package com.israadev.nuxlauncher.ui.screens\n\nimport android.graphics.Bitmap\nimport android.graphics.BitmapFactory\nimport androidx.activity.compose.rememberLauncherForActivityResult\nimport androidx.activity.result.contract.ActivityResultContracts\n", "gallery Android imports"),
    ("import androidx.compose.ui.graphics.Color\n",
     "import androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.graphics.ImageBitmap\n", "editor image bitmap import"),
    ("import com.israadev.nuxlauncher.ui.control.skinSpecFor\n",
     "import com.israadev.nuxlauncher.ui.control.skinSpecFor\nimport com.israadev.nuxlauncher.ui.control.decodeControlButtonImage\n", "editor image decoder import"),
    ("import java.util.UUID\n",
     "import java.util.UUID\nimport java.io.File\nimport kotlinx.coroutines.Dispatchers\nimport kotlinx.coroutines.launch\nimport kotlinx.coroutines.withContext\n", "gallery image save imports")
]:
    s = once(s, old, new, label)

picker_state = r'''    val context = LocalContext.current
    val savedButtons by ControlLayoutManager.buttons.collectAsState()
    var imagePickerTargetId by remember { mutableStateOf<String?>(null) }
    val imageSaveScope = rememberCoroutineScope()
    val imagePicker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        val targetId = imagePickerTargetId
        if (uri != null && targetId != null) {
            imageSaveScope.launch {
                val safeId = targetId.filter { it.isLetterOrDigit() || it == '_' || it == '-' }.take(40)
                    .ifBlank { "control" }
                val fileName = "btn_" + safeId + ".png"
                val saved = withContext(Dispatchers.IO) {
                    runCatching {
                        val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
                        val boundsRead = context.contentResolver.openInputStream(uri)?.use {
                            BitmapFactory.decodeStream(it, null, bounds)
                            true
                        } ?: false
                        if (!boundsRead || bounds.outWidth <= 0 || bounds.outHeight <= 0) return@runCatching false
                        var sample = 1
                        while (maxOf(bounds.outWidth / sample, bounds.outHeight / sample) > 1024) sample *= 2
                        val options = BitmapFactory.Options().apply { inSampleSize = sample }
                        val decoded = context.contentResolver.openInputStream(uri)
                            ?.use { BitmapFactory.decodeStream(it, null, options) }
                            ?: return@runCatching false
                        val maxSide = maxOf(decoded.width, decoded.height).coerceAtLeast(1)
                        val scale = minOf(1f, 512f / maxSide.toFloat())
                        val bitmap = if (scale < 1f) {
                            Bitmap.createScaledBitmap(
                                decoded,
                                (decoded.width * scale).toInt().coerceAtLeast(1),
                                (decoded.height * scale).toInt().coerceAtLeast(1),
                                true
                            )
                        } else decoded
                        val directory = File(context.filesDir, "bl-control-images")
                        if (!directory.exists() && !directory.mkdirs()) return@runCatching false
                        val output = File(directory, fileName)
                        output.outputStream().use { stream ->
                            if (!bitmap.compress(Bitmap.CompressFormat.PNG, 100, stream)) return@runCatching false
                        }
                        if (bitmap !== decoded) bitmap.recycle()
                        decoded.recycle()
                        output.isFile && output.length() in 1L..4_194_304L
                    }.getOrDefault(false)
                }
                if (saved) {
                    buttonsList = buttonsList.map {
                        if (it.id == targetId) it.copy(customImageFile = fileName, icon = "") else it
                    }
                    Toast.makeText(context, "Фото добавлено на кнопку", Toast.LENGTH_SHORT).show()
                } else {
                    Toast.makeText(context, "Не удалось загрузить фото. Выбери другое изображение.", Toast.LENGTH_LONG).show()
                }
            }
        }
    }
'''
# The picker callback refers to buttonsList, so declare it after the editor's local button state.
picker_state_body = picker_state.replace(
    "    val context = LocalContext.current\n    val savedButtons by ControlLayoutManager.buttons.collectAsState()\n",
    ""
)
s = once(
    s,
    "    var buttonsList by remember { mutableStateOf(savedButtons.ifEmpty { ControlLayoutManager.getDefaultButtons() }) }\n",
    "    var buttonsList by remember { mutableStateOf(savedButtons.ifEmpty { ControlLayoutManager.getDefaultButtons() }) }\n" + picker_state_body,
    "gallery picker state after button list"
)
s = once(
    s,
    """    val selectedButton = remember(buttonsList, selectedButtonId) {
        buttonsList.firstOrNull { it.id == selectedButtonId }
    }

    BoxWithConstraints(""",
    """    val selectedButton = remember(buttonsList, selectedButtonId) {
        buttonsList.firstOrNull { it.id == selectedButtonId }
    }
    val imageSignature = remember(buttonsList) { buttonsList.map { it.id to it.customImageFile } }
    val customImages by produceState<Map<String, ImageBitmap>>(emptyMap(), imageSignature) {
        value = withContext(Dispatchers.IO) {
            imageSignature.mapNotNull { (buttonId, fileName) ->
                decodeControlButtonImage(context, fileName)?.let { buttonId to it }
            }.toMap()
        }
    }

    BoxWithConstraints(""",
    "editor image cache"
)
s = s.replace(
    "else -> drawControlButton(spec, false, isSelected)",
    "else -> drawControlButton(spec, false, isSelected, customImage = customImages[btn.id])"
)
s = s.replace(
    "btn.isScroll -> drawControlScroll(spec, false, isSelected)",
    "btn.isScroll -> drawControlScroll(spec, false, isSelected, customImage = customImages[btn.id])"
)
s = once(
    s,
    """                onPickKey = { mode ->
                    keyPickerTargetMode = mode
                    showKeyPickerForButtonId = targetId
                },
                onOpenMacroBuilder = { showMacroBuilderForId = targetId },""",
    """                onPickKey = { mode ->
                    keyPickerTargetMode = mode
                    showKeyPickerForButtonId = targetId
                },
                onPickImage = {
                    imagePickerTargetId = targetId
                    imagePicker.launch("image/*")
                },
                onOpenMacroBuilder = { showMacroBuilderForId = targetId },""",
    "button dialog gallery callback"
)
preview_logo = """                if (btn.isMenuPill()) {
                    Image(
                        painter = painterResource(id = R.drawable.bl_client_icon),
                        contentDescription = "BL-Client",
                        contentScale = ContentScale.Crop,
                        modifier = Modifier
                            .align(Alignment.CenterStart)
                            .padding(start = btn.heightDp.dp * 0.25f)
                            .size(btn.heightDp.dp * 0.50f)
                            .clip(RoundedCornerShape(8.dp))
                    )
                }"""
s = once(s, preview_logo, "", "remove menu-pill logo image in editor preview")
write(rel, s)

# 7. Standard default layout uses actual keyboard-style letters and abbreviations.
rel = "src/main/java/com/israadev/nuxlauncher/core/controls/ControlLayoutManager.kt"
s = read(rel)
a = s.find("    fun getDefaultButtons(): List<CustomControlButton> {")
b = s.find("    private fun isUntouchedDefault", a + 1) if a >= 0 else -1
if a < 0 or b < 0:
    raise SystemExit("default BOUNTY key layout not found")
part = s[a:b]
for old, new, label in [
    ('id = "key_t", name = "CHAT"', 'id = "key_t", name = "T"', "chat T key"),
    ('id = "key_inv", name = "INV"', 'id = "key_inv", name = "E"', "inventory E key"),
    ('id = "sys_keyboard", name = "KEYBOARD"', 'id = "sys_keyboard", name = "KEY"', "keyboard label"),
    ('id = "sys_hide_gui", name = "HIDE GUI"', 'id = "sys_hide_gui", name = "HUD"', "hud label"),
    ('id = "key_sprint", name = "SPRINT"', 'id = "key_sprint", name = "CTRL"', "sprint ctrl label"),
    ('id = "key_sneak", name = "SNEAK"', 'id = "key_sneak", name = "SHIFT"', "sneak shift label"),
    ('id = "mouse_attack", name = "ATTACK"', 'id = "mouse_attack", name = "ЛКМ"', "left mouse label"),
    ('id = "mouse_use", name = "USE"', 'id = "mouse_use", name = "ПКМ"', "right mouse label"),
    ('id = "key_jump", name = "JUMP"', 'id = "key_jump", name = "SPACE"', "space key label")
]:
    part = once(part, old, new, label)
s = s[:a] + part + s[b:]
write(rel, s)

if "instances: List<Instance>" not in read("src/main/java/com/israadev/nuxlauncher/ui/screens/BLHomeScene.kt"):
    # 8. Tutorial: the phone must auto-scroll to each spotlight target, just as the tablet does.
    rel = "src/main/java/com/israadev/nuxlauncher/ui/screens/BLHomeScene.kt"
    s = read(rel)
    s = once(s, "    val wideScroll = rememberScrollState()\n",
             "    val wideScroll = rememberScrollState()\n    val mobileScroll = rememberScrollState()\n",
             "mobile guide scroll state")
    old_effect = """        LaunchedEffect(guideController?.visible, guideController?.index, maxWidth, maxHeight) {
                if (guideController?.visible == true && maxWidth >= 620.dp) {
                    yield()
                    val targetId = guideController.steps.getOrNull(guideController.index)?.target
                    val rect = targetId?.let { guideController.targets[it] }
                    if (rect != null) {
                        val topLimit = with(density) { 62.dp.toPx() }
                        val bottomLimit = with(density) { (maxHeight - 210.dp).toPx() }
                        val delta = when {
                            rect.top < topLimit -> rect.top - topLimit
                            rect.bottom > bottomLimit -> rect.bottom - bottomLimit
                            else -> 0f
                        }
                        if (abs(delta) > 12f) {
                            val target = (wideScroll.value + delta).toInt().coerceIn(0, wideScroll.maxValue)
                            wideScroll.animateScrollTo(target)
                        }
                    }
                }
            }"""
    new_effect = """        LaunchedEffect(guideController?.visible, guideController?.index, maxWidth, maxHeight) {
                if (guideController?.visible == true) {
                    yield()
                    val targetId = guideController.steps.getOrNull(guideController.index)?.target
                    val rect = targetId?.let { guideController.targets[it] }
                    val scroll = if (maxWidth >= 620.dp) wideScroll else mobileScroll
                    if (rect != null) {
                        val viewportHeight = with(density) { maxHeight.toPx() }
                        val topLimit = viewportHeight * 0.20f
                        val bottomLimit = viewportHeight * 0.70f
                        val delta = when {
                            rect.top < topLimit -> rect.top - topLimit
                            rect.bottom > bottomLimit -> rect.bottom - bottomLimit
                            else -> 0f
                        }
                        if (kotlin.math.abs(delta) > 8f) {
                            val destination = (scroll.value + delta).toInt().coerceIn(0, scroll.maxValue)
                            scroll.animateScrollTo(destination)
                        }
                    }
                }
            }"""
    s = once(s, old_effect, new_effect, "auto-scroll spotlight target on mobile")
    s = once(
        s,
        "Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(14.dp),",
        "Modifier.fillMaxSize().verticalScroll(mobileScroll).padding(14.dp),",
        "mobile home scroll connection"
    )
    write(rel, s)
    
    
else:
    print("0.9.8 home uses fixed viewport; skipped old scroll patch")

# 9. Use the same BOUNTY CLIENT background for every Minecraft version.
# The workflow runs this patch after the old splash guard (patch_087), so the drawable
# reference cannot be rejected by that earlier legacy-asset check.
rel = "src/main/java/com/israadev/nuxlauncher/ui/components/GameLoadingOverlay.kt"
s = read(rel)
for old, new, label in [
    ("import android.content.Context\n", "", "remove panorama context import"),
    ("import android.graphics.BitmapFactory\n", "", "remove panorama bitmap decoder"),
    ("import androidx.compose.runtime.produceState\n", "", "remove panorama compose producer"),
    ("import androidx.compose.ui.graphics.ImageBitmap\n", "", "remove panorama image bitmap type"),
    ("import androidx.compose.ui.graphics.asImageBitmap\n", "", "remove panorama conversion"),
    ("import androidx.compose.ui.platform.LocalContext\n", "", "remove panorama local context"),
    ("import kotlinx.coroutines.Dispatchers\n", "", "remove panorama dispatcher"),
    ("import kotlinx.coroutines.withContext\n", "", "remove panorama context switch"),
    ("import java.io.File\n", "", "remove panorama cache file"),
    ("import java.util.zip.ZipFile\n", "", "remove panorama zip loader")
]:
    if old in s:
        s = s.replace(old, new, 1)
if "import androidx.compose.ui.res.painterResource" not in s:
    s = once(
        s,
        "import androidx.compose.ui.layout.ContentScale\n",
        "import androidx.compose.ui.layout.ContentScale\nimport androidx.compose.ui.res.painterResource\n",
        "shared background painter import"
    )
# The branded loading source may already contain the static image. In that case,
# keep it untouched; otherwise migrate the upstream per-version panorama safely.
if "painter = painterResource(R.drawable.bl_loading_background)" not in s:
    old_state = """    val context = LocalContext.current
    // Each Minecraft version carries its own title-screen panorama in its client JAR.
    // Extract the first face once and cache it; no extra image pack or per-version download is needed.
    val panorama = produceState<ImageBitmap?>(initialValue = null, key1 = visible, key2 = mcVersion) {
        value = if (visible && mcVersion.isNotBlank()) {
            loadVersionPanorama(context, mcVersion)
        } else null
    }
"""
    s = once(
        s, old_state,
        '    // The same BOUNTY CLIENT background is shown for every Minecraft version.\\n    val sharedBackground = painterResource(com.israadev.nuxlauncher.R.drawable.bl_loading_background)\\n',
        "use shared loading background"
    )
    old_image = """        panorama.value?.let { image ->
            Image(
                bitmap = image,
                contentDescription = null,
                contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxSize()
            )
        }
"""
    s = once(
        s, old_image,
        """        Image(
            painter = sharedBackground,
            contentDescription = "Фон BOUNTY CLIENT",
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize()
        )
""",
        "draw one shared Minecraft launch background"
    )
elif "R.drawable.bl_loading_background" not in s:
    raise SystemExit("static loading background marker is incomplete")

s = s.replace('text = Tr.t("Memuat game").uppercase(),',
              'text = "BOUNTY CLIENT · ЗАПУСК MINECRAFT",', 1)
s = s.replace('text = "СООБЩЕНИЕ ЗАГРУЗКИ",',
              'text = "СТАТУС ЗАПУСКА",', 1)
if "private suspend fun loadVersionPanorama(" in s:
    s = region(
        s,
        "private suspend fun loadVersionPanorama(",
        "/** Pil kecil berwarna aksen untuk versi Minecraft dan loader. */",
        "",
        "remove version-specific panorama extraction"
    )
write(rel, s)

# CI safety assertions.
if "b.icon in ControlLook.ICONS_ALL" in read("src/main/java/com/israadev/nuxlauncher/ui/control/ControlSkin.kt"):
    raise SystemExit("HUD pictogram mapping remains enabled")
if "drawControlIcon(\"gear\"" in read("src/main/java/com/israadev/nuxlauncher/ui/control/ControlSkin.kt"):
    raise SystemExit("menu pill still contains the gear pictogram")
if "onPickImage = {" not in read("src/main/java/com/israadev/nuxlauncher/ui/screens/CustomGuiEditorScreen.kt"):
    raise SystemExit("gallery picker callback is not connected")
if "rememberControlButtonImage(button.customImageFile)" not in read("src/main/java/com/israadev/nuxlauncher/ui/control/ControlOverlay.kt"):
    raise SystemExit("live HUD custom image is not connected")
if "instances: List<Instance>" not in read("src/main/java/com/israadev/nuxlauncher/ui/screens/BLHomeScene.kt") and ("val mobileScroll = rememberScrollState()" not in read("src/main/java/com/israadev/nuxlauncher/ui/screens/BLHomeScene.kt") or "scroll.animateScrollTo(destination)" not in read("src/main/java/com/israadev/nuxlauncher/ui/screens/BLHomeScene.kt")):
    raise SystemExit("mobile tutorial auto-scroll is missing")
if "bl_loading_background" not in read("src/main/java/com/israadev/nuxlauncher/ui/components/GameLoadingOverlay.kt"):
    raise SystemExit("shared BOUNTY loading image is not connected")

print("BL-Client 0.9.3: letter-key HUD, gallery images per button, clearer button sections, phone spotlight scroll and shared loading background applied.")
