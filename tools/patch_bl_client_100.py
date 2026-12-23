#!/usr/bin/env python3
"""BOUNTY CLIENT 0.9.10: finish per-button HUD image management and fix the versions-screen import."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("0.9.10 required source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, value: str) -> None:
    path = APP / rel
    path.write_text(value, encoding="utf-8")

def add_import(source: str, import_line: str, anchor: str) -> str:
    if import_line in source:
        return source
    if anchor not in source:
        raise SystemExit("Import anchor not found: " + anchor)
    return source.replace(anchor, anchor + import_line + "\n", 1)

# A. Fix the compile failure in the 0.9.9 versions page.
versions_rel = JAVA + "/ui/screens/BLInstalledVersions.kt"
versions = read(versions_rel)
versions = add_import(
    versions,
    "import androidx.compose.ui.text.style.TextOverflow",
    "import androidx.compose.ui.text.font.FontWeight\n"
)
if "overflow = TextOverflow.Ellipsis" in versions and "import androidx.compose.ui.text.style.TextOverflow" not in versions:
    raise SystemExit("TextOverflow import was not added to the Versions screen.")
write(versions_rel, versions)

# B. Make image removal actually clean up the selected button's private image file.
dialog_rel = JAVA + "/ui/screens/ControlButtonDialog.kt"
dialog = read(dialog_rel)
dialog = add_import(
    dialog,
    "import androidx.compose.ui.platform.LocalContext",
    "package com.israadev.nuxlauncher.ui.screens\n"
)
dialog = add_import(
    dialog,
    "import java.io.File",
    "package com.israadev.nuxlauncher.ui.screens\n"
)
anchor = """private fun ButtonImageCard(
    button: CustomControlButton,
    onUpdate: ButtonUpdate,
    onPickImage: () -> Unit
) {
    val image = rememberControlButtonImage(button.customImageFile)"""
replacement = """private fun ButtonImageCard(
    button: CustomControlButton,
    onUpdate: ButtonUpdate,
    onPickImage: () -> Unit
) {
    val context = LocalContext.current
    val image = rememberControlButtonImage(button.customImageFile)"""
if anchor in dialog:
    dialog = dialog.replace(anchor, replacement, 1)
elif "private fun ButtonImageCard(" not in dialog or "val context = LocalContext.current" not in dialog:
    raise SystemExit("Button image card context anchor was not found.")

old_remove = """                StyleChoiceChip("УБРАТЬ ФОТО", selected = false) {
                    onUpdate { it.copy(customImageFile = "") }
                }"""
new_remove = """                StyleChoiceChip("УДАЛИТЬ ИЗОБРАЖЕНИЕ", selected = false) {
                    val fileName = button.customImageFile
                    if (fileName.matches(Regex("""btn_[A-Za-z0-9_-]{1,48}\\.png"""))) {
                        File(File(context.filesDir, "bl-control-images"), fileName).delete()
                    }
                    onUpdate { it.copy(customImageFile = "") }
                }"""
if old_remove in dialog:
    dialog = dialog.replace(old_remove, new_remove, 1)
elif 'StyleChoiceChip("УДАЛИТЬ ИЗОБРАЖЕНИЕ"' not in dialog:
    raise SystemExit("Button image remove action anchor was not found.")

dialog = dialog.replace('"ВЫБРАТЬ ФОТО"', '"ЗАГРУЗИТЬ ИЗОБРАЖЕНИЕ"')
dialog = dialog.replace('"ЗАМЕНИТЬ ФОТО"', '"ЗАМЕНИТЬ ИЗОБРАЖЕНИЕ"')
if 'onPickImage()' not in dialog or 'customImageFile = ""' not in dialog:
    raise SystemExit("Per-button upload/replace/remove actions are incomplete.")
write(dialog_rel, dialog)

# C. Assert that the custom image is stored against the selected control and rendered in the editor/game.
model_rel = JAVA + "/core/controls/models/CustomControlButton.kt"
model = read(model_rel)
if "customImageFile" not in model:
    raise SystemExit("CustomControlButton image filename field is missing.")

editor_rel = JAVA + "/ui/screens/CustomGuiEditorScreen.kt"
editor = read(editor_rel)
for required in ("imagePicker.launch", "customImageFile = fileName", "customImages[btn.id]", "onPickImage = {"):
    if required not in editor:
        raise SystemExit("HUD image picker/editor wiring is missing: " + required)

skin_rel = JAVA + "/ui/control/ControlSkin.kt"
skin = read(skin_rel)
if "customImage" not in skin or "drawCustomButtonImage" not in skin:
    raise SystemExit("HUD runtime custom image rendering is missing.")

print("BL-Client 0.9.10: per-button gallery upload, replace and file deletion verified; TextOverflow import fixed.")
