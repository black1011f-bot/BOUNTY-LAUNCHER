#!/usr/bin/env python3
"""BOUNTY CLIENT 0.9.11: reliable per-button HUD images, safe shared-image deletion and aspect-preserving previews."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("0.9.11 required source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, value: str) -> None:
    path = APP / rel
    path.write_text(value, encoding="utf-8")

def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)

SAFE_IMAGE = 'fileName.matches(Regex("""btn_[A-Za-z0-9_-]{1,48}\\.png"""))'

# A. Use a unique filename for every upload. Replacing an image then changes the cache key,
#    and a duplicated button can keep its own previous image without being overwritten.
editor_rel = JAVA + "/ui/screens/CustomGuiEditorScreen.kt"
editor = read(editor_rel)
editor = once(
    editor,
    """        if (uri != null && targetId != null) {
            imageSaveScope.launch {
                val safeId = targetId.filter { it.isLetterOrDigit() || it == '_' || it == '-' }.take(40)
                    .ifBlank { "control" }
                val fileName = "btn_" + safeId + ".png"
                val saved = withContext(Dispatchers.IO) {""",
    """        if (uri != null && targetId != null) {
            val previousFileName = buttonsList.firstOrNull { it.id == targetId }?.customImageFile.orEmpty()
            imageSaveScope.launch {
                val safeId = targetId.filter { it.isLetterOrDigit() || it == '_' || it == '-' }.take(35)
                    .ifBlank { "control" }
                val imageNonce = UUID.randomUUID().toString().replace("-", "").take(8)
                val fileName = "btn_" + safeId + "_" + imageNonce + ".png"
                val saved = withContext(Dispatchers.IO) {""",
    "unique per-button gallery filename"
)
editor = once(
    editor,
    """                if (saved) {
                    buttonsList = buttonsList.map {
                        if (it.id == targetId) it.copy(customImageFile = fileName, icon = "") else it
                    }
                    Toast.makeText(context, "Фото добавлено на кнопку", Toast.LENGTH_SHORT).show()""",
    """                if (saved) {
                    buttonsList = buttonsList.map {
                        if (it.id == targetId) it.copy(customImageFile = fileName, icon = "") else it
                    }
                    if (previousFileName.isNotBlank() && previousFileName != fileName &&
                        buttonsList.none { it.id != targetId && it.customImageFile == previousFileName } &&
                        previousFileName.matches(Regex("""btn_[A-Za-z0-9_-]{1,48}\\.png"""))
                    ) {
                        File(File(context.filesDir, "bl-control-images"), previousFileName).delete()
                    }
                    Toast.makeText(context, "Изображение добавлено на кнопку", Toast.LENGTH_SHORT).show()""",
    "clean replaced image only when no other button uses it"
)

# B. The per-button delete action must check all other buttons before removing the shared file.
dialog_rel = JAVA + "/ui/screens/ControlButtonDialog.kt"
dialog = read(dialog_rel)
dialog = once(
    dialog,
    "    onPickImage: () -> Unit,\n    onOpenMacroBuilder: () -> Unit,",
    "    onPickImage: () -> Unit,\n    onDeleteImage: () -> Unit,\n    onOpenMacroBuilder: () -> Unit,",
    "per-button image delete callback"
)
dialog = once(
    dialog,
    "ControlButtonTab.STYLE -> StyleTab(button, onUpdate, onPickImage)",
    "ControlButtonTab.STYLE -> StyleTab(button, onUpdate, onPickImage, onDeleteImage)",
    "image deletion passed to style tab"
)
dialog = once(
    dialog,
    "private fun StyleTab(button: CustomControlButton, onUpdate: ButtonUpdate, onPickImage: () -> Unit) {",
    "private fun StyleTab(button: CustomControlButton, onUpdate: ButtonUpdate, onPickImage: () -> Unit, onDeleteImage: () -> Unit) {",
    "style tab image deletion parameter"
)
dialog = once(
    dialog,
    "if (!button.isJoystick) ButtonImageCard(button, onUpdate, onPickImage)",
    "if (!button.isJoystick) ButtonImageCard(button, onUpdate, onPickImage, onDeleteImage)",
    "image card delete callback"
)
dialog = once(
    dialog,
    """private fun ButtonImageCard(
    button: CustomControlButton,
    onUpdate: ButtonUpdate,
    onPickImage: () -> Unit
)""",
    """private fun ButtonImageCard(
    button: CustomControlButton,
    onUpdate: ButtonUpdate,
    onPickImage: () -> Unit,
    onDeleteImage: () -> Unit
)""",
    "image card callback signature"
)
old_remove = """                StyleChoiceChip("УДАЛИТЬ ИЗОБРАЖЕНИЕ", selected = false) {
                    val fileName = button.customImageFile
                    if (fileName.matches(Regex("""btn_[A-Za-z0-9_-]{1,48}\\.png"""))) {
                        File(File(context.filesDir, "bl-control-images"), fileName).delete()
                    }
                    onUpdate { it.copy(customImageFile = "") }
                }"""
new_remove = """                StyleChoiceChip("УДАЛИТЬ ИЗОБРАЖЕНИЕ", selected = false) {
                    onDeleteImage()
                }"""
dialog = once(dialog, old_remove, new_remove, "safe image removal delegates to editor state")
dialog = dialog.replace("SectionTitle(\"ФОТО НА КНОПКЕ\")", "SectionTitle(\"ИЗОБРАЖЕНИЕ НА КНОПКЕ\")")
dialog = dialog.replace(
    "Note(\"Выбери изображение из галереи. Оно появится внутри этой кнопки вместо букв. Действие клавиши останется прежним.\")",
    "Note(\"Загрузи картинку для этой кнопки. Она заменит подпись клавиши, но само действие останется прежним.\")"
)
# Context and File were added only for the old unsafe deletion implementation.
dialog = dialog.replace("import androidx.compose.ui.platform.LocalContext\n", "")
dialog = dialog.replace("import java.io.File\n", "")
dialog = dialog.replace("    val context = LocalContext.current\n    val image = rememberControlButtonImage(button.customImageFile)",
                        "    val image = rememberControlButtonImage(button.customImageFile)")
write(dialog_rel, dialog)

# C. Connect image removal to the full button list; shared files survive until the last reference is removed.
editor = once(
    editor,
    """                onPickImage = {
                    imagePickerTargetId = targetId
                    imagePicker.launch("image/*")
                },
                onOpenMacroBuilder = { showMacroBuilderForId = targetId },""",
    """                onPickImage = {
                    imagePickerTargetId = targetId
                    imagePicker.launch("image/*")
                },
                onDeleteImage = {
                    val fileName = buttonsList.firstOrNull { it.id == targetId }?.customImageFile.orEmpty()
                    buttonsList = buttonsList.map {
                        if (it.id == targetId) it.copy(customImageFile = "") else it
                    }
                    if (fileName.isNotBlank() && buttonsList.none { it.customImageFile == fileName } &&
                        fileName.matches(Regex("""btn_[A-Za-z0-9_-]{1,48}\\.png"""))
                    ) {
                        File(File(context.filesDir, "bl-control-images"), fileName).delete()
                    }
                },
                onOpenMacroBuilder = { showMacroBuilderForId = targetId },""",
    "editor handles shared image deletion safely"
)
# Deleting a whole button also releases its private image when no other button shares it.
editor = once(
    editor,
    """                onDelete = {
                    buttonsList = buttonsList.filter { it.id != targetId }
                    close()
                    Toast.makeText(context, "Tombol dihapus", Toast.LENGTH_SHORT).show()
                },""",
    """                onDelete = {
                    val fileName = buttonsList.firstOrNull { it.id == targetId }?.customImageFile.orEmpty()
                    buttonsList = buttonsList.filter { it.id != targetId }
                    if (fileName.isNotBlank() && buttonsList.none { it.customImageFile == fileName } &&
                        fileName.matches(Regex("""btn_[A-Za-z0-9_-]{1,48}\\.png"""))
                    ) {
                        File(File(context.filesDir, "bl-control-images"), fileName).delete()
                    }
                    close()
                    Toast.makeText(context, "Кнопка удалена", Toast.LENGTH_SHORT).show()
                },""",
    "whole-button deletion cleans only unused image"
)
write(editor_rel, editor)

# D. Fit the custom picture into the button without stretching it to the control aspect ratio.
skin_rel = JAVA + "/ui/control/ControlSkin.kt"
skin = read(skin_rel)
skin = once(
    skin,
    "import kotlin.math.sin\n",
    "import kotlin.math.sin\nimport kotlin.math.roundToInt\n",
    "custom image aspect-ratio helper import"
)
old_rect = """    val imageRect = Rect(inset, inset, right, bottom)
    val imagePath = Path().apply { addRoundRect(RoundRect(imageRect, CornerRadius((radius - inset).coerceAtLeast(0f)))) }
    clipPath(imagePath) {
        drawImage(
            image = image,
            srcOffset = IntOffset.Zero,
            srcSize = IntSize(image.width, image.height),
            dstOffset = IntOffset(inset.toInt(), inset.toInt()),
            dstSize = IntSize((right - inset).toInt().coerceAtLeast(1), (bottom - inset).toInt().coerceAtLeast(1)),
            alpha = spec.fade.coerceIn(0f, 1f)
        )"""
new_rect = """    val imageRect = Rect(inset, inset, right, bottom)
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
        )"""
skin = once(skin, old_rect, new_rect, "preserve uploaded image aspect ratio")
write(skin_rel, skin)

# E. Source assertions: the image filename must be unique, updates refresh cache keys, and deletion is reference-aware.
assert 'UUID.randomUUID().toString().replace("-", "").take(8)' in editor
assert 'onDeleteImage = {' in editor
assert 'buttonsList.none { it.customImageFile == fileName }' in editor
assert 'customImageFile.isBlank()' in dialog
assert 'onDeleteImage()' in dialog
assert 'imageWidth = (image.width * fit).roundToInt()' in skin
assert 'rememberControlButtonImage(button.customImageFile)' in read(JAVA + "/ui/control/ControlOverlay.kt")
print("BL-Client 0.9.11: HUD images now have unique cache-safe filenames, shared-file deletion checks, per-button upload/replace/remove, and aspect-preserving rendering.")
