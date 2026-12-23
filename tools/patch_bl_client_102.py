#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.1: redesign key settings, key picker, two-thumb Java touch layout and RU/EN labels."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("1.0.1 required source is missing: " + rel)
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

# A. Redesign the per-button settings window in the BOUNTY black/white glass style.
dialog_rel = JAVA + "/ui/screens/ControlButtonDialog.kt"
dialog = read(dialog_rel)

palette = [
    ("private val Gold = Color(0xFFE9EDF1)", "private val Gold = Color.White"),
    ("private val GoldSoft = Color(0xFFD8DDE3)", "private val GoldSoft = Color(0xFFE6EAF0)"),
    ("private val Cream = Color(0xFFF1F3F6)", "private val Cream = Color(0xFFD8DEE7)"),
    ("private val Ink = Color(0xFF101317)", "private val Ink = Color(0xFF090B0E)"),
    ("private val RailDark = Color(0xFF0B0D10)", "private val RailDark = Color(0xFF0B0D10)"),
    ("private val CardDark = Color(0xFF171C22)", "private val CardDark = Color(0xFF171B21)"),
    ("private val FieldDark = Color(0xFF20262E)", "private val FieldDark = Color(0xFF20252D)"),
    ("private val LineDark = Color(0xFF343C46)", "private val LineDark = Color(0xFF39414B)"),
    ("private val DangerDark = Color(0xFF30363E)", "private val DangerDark = Color(0xFF252A31)"),
    ("private val DangerText = Color(0xFFE1E5EA)", "private val DangerText = Color(0xFFE7EAF0)"),
    ("private val CardShape = RoundedCornerShape(14.dp)", "private val CardShape = RoundedCornerShape(14.dp)"),
    ("private val FieldShape = RoundedCornerShape(10.dp)", "private val FieldShape = RoundedCornerShape(10.dp)"),
    ("private const val FADED_CARD_ALPHA = 0.10f", "private const val FADED_CARD_ALPHA = 0.16f"),
    ("private const val DIALOG_DENSITY_SCALE = 0.88f", "private const val DIALOG_DENSITY_SCALE = 0.94f"),
    ("private const val DIALOG_SCRIM_ALPHA = 0.62f", "private const val DIALOG_SCRIM_ALPHA = 0.72f")
]
for old, new in palette:
    dialog = once(dialog, old, new, "ControlButtonDialog palette " + old.split("=")[0].strip())

dialog = once(
    dialog,
    """.widthIn(max = 580.dp)
            .heightIn(max = 400.dp)""",
    """.widthIn(max = 700.dp)
            .heightIn(max = 460.dp)""",
    "wider and taller button settings window"
)

old_column = """            Column(modifier = Modifier.fillMaxSize()) {
                Row(
                    modifier = Modifier
                        .weight(1f)
                        .fillMaxWidth()
                ) {"""
new_column = """            Column(modifier = Modifier.fillMaxSize()) {
                val bindingLabel = when {
                    button.isSystem -> "СИСТЕМНАЯ"
                    button.isJoystick -> "ДЖОЙСТИК"
                    button.isScroll || button.scrollDirection.isNotEmpty() -> "ПРОКРУТКА"
                    button.isMouseButton -> "МЫШЬ"
                    else -> "КЛАВИША"
                }
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 10.dp, vertical = 8.dp)
                        .clip(CardShape)
                        .background(CardDark, CardShape)
                        .border(1.dp, LineDark, CardShape)
                        .padding(horizontal = 14.dp, vertical = 10.dp),
                    horizontalArrangement = Arrangement.spacedBy(12.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                        Text(
                            "НАСТРОЙКА КНОПКИ",
                            color = GoldSoft,
                            fontSize = 9.sp,
                            fontWeight = FontWeight.Bold,
                            letterSpacing = 1.1.sp,
                            maxLines = 1
                        )
                        Text(
                            button.name.ifBlank { "КНОПКА" },
                            color = Color.White,
                            fontSize = 18.sp,
                            fontWeight = FontWeight.ExtraBold,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                    Box(
                        modifier = Modifier
                            .clip(FieldShape)
                            .background(FieldDark, FieldShape)
                            .border(1.dp, LineDark, FieldShape)
                            .padding(horizontal = 10.dp, vertical = 8.dp)
                    ) {
                        Text(bindingLabel, color = Cream, fontSize = 9.sp, fontWeight = FontWeight.Bold, maxLines = 1)
                    }
                }
                Box(Modifier.fillMaxWidth().height(1.dp).background(LineDark))
                Row(
                    modifier = Modifier
                        .weight(1f)
                        .fillMaxWidth()
                ) {"""
dialog = once(dialog, old_column, new_column, "button settings header insertion")
dialog = once(
    dialog,
    ".width(80.dp)",
    ".width(86.dp)",
    "slightly wider settings navigation rail"
)
write(dialog_rel, dialog)

# B. Redesign the keyboard/mouse picker with the same monochrome style and Russian base labels.
picker_rel = JAVA + "/ui/dialogs/NuxKeyPickerDialog.kt"
picker = read(picker_rel)
picker = once(
    picker,
    'if (comboMode) listOf("Utama", "Navigasi & Numpad") else listOf("Utama", "Navigasi & Numpad", "Mouse")',
    'if (comboMode) listOf("КЛАВИАТУРА", "НАВИГАЦИЯ") else listOf("КЛАВИАТУРА", "НАВИГАЦИЯ", "МЫШЬ")',
    "Russian key picker tabs"
)
picker = picker.replace(
    'text = title ?: if (comboMode) "Tombol kedua" else "Pilih tombol"',
    'text = title ?: if (comboMode) "ВТОРАЯ КЛАВИША" else "ВЫБЕРИ КЛАВИШУ"'
)
picker = picker.replace(
    'text = if (comboMode) "Ditekan bersamaan dengan tombol utama" else "Ketuk tombol yang diinginkan"',
    'text = if (comboMode) "Срабатывает вместе с основной клавишей" else "Нажми нужную клавишу"'
)
picker = picker.replace('description = "Tutup"', 'description = "Закрыть"')
picker = picker.replace("val ink = if (selected) NuxColors.Yellow else NuxColors.GrayNeutral",
                        "val ink = if (selected) Color.White else NuxColors.GrayNeutral")
picker = picker.replace(".background(if (selected) NuxColors.Yellow else Color.Transparent)",
                        ".background(if (selected) Color.White else Color.Transparent)")
picker = picker.replace(".background(if (selected) NuxColors.Yellow else Color.Transparent)",
                        ".background(if (selected) Color.White else Color.Transparent)")
picker = picker.replace(".background(if (current) NuxColors.Yellow else NuxColors.SurfaceElevated)",
                        ".background(if (current) Color.White else Color(0xFF20252D))")
picker = picker.replace(".background(if (current) NuxColors.Yellow else NuxColors.SurfaceElevated)",
                        ".background(if (current) Color.White else Color(0xFF20252D))")
picker = picker.replace("color = if (current) NuxColors.DarkGray else NuxColors.GrayNeutral",
                        "color = if (current) Color.Black else Color.White")
picker = picker.replace("color = if (current) NuxColors.Ink else NuxColors.DarkGray",
                        "color = if (current) Color.Black else Color.White")
picker = picker.replace("color = if (current) NuxColors.Ink.copy(alpha = 0.7f) else NuxColors.GrayNeutral",
                        "color = if (current) Color.Black.copy(alpha = 0.72f) else Color.White.copy(alpha = 0.62f)")
picker = picker.replace(".background(if (selected) NuxColors.Yellow else Color.Transparent)",
                        ".background(if (selected) Color.White else Color.Transparent)")
if "NuxColors.Yellow" in picker:
    raise SystemExit("Key picker still contains accent-yellow selection states.")
for required in (
    'listOf("КЛАВИАТУРА", "НАВИГАЦИЯ")',
    'listOf("КЛАВИАТУРА", "НАВИГАЦИЯ", "МЫШЬ")',
    'text = title ?: if (comboMode) "ВТОРАЯ КЛАВИША" else "ВЫБЕРИ КЛАВИШУ"'
):
    if required not in picker:
        raise SystemExit("Key picker redesign assertion missing: " + required)
write(picker_rel, picker)

# C. Monochrome toolbar/editor controls (including the add-joystick button and Save).
toolbar_rel = JAVA + "/ui/screens/ControlEditorToolbar.kt"
toolbar = read(toolbar_rel)
for old, new in (
    ("private val Gold = Color(0xFFE9EDF1)", "private val Gold = Color.White"),
    ("private val Ink = Color(0xFF101317)", "private val Ink = Color(0xFF090B0E)"),
    ("private val BarDark = Color(0xE6101317)", "private val BarDark = Color(0xE6101216)"),
    ("private val BarLine = Color(0xFF343C46)", "private val BarLine = Color(0x44FFFFFF)"),
    ("private val ButtonDark = Color(0xFF20262E)", "private val ButtonDark = Color(0x1FFFFFFF)")
):
    toolbar = once(toolbar, old, new, "controls toolbar palette")
toolbar = toolbar.replace("Color(0xFFB8C0CA)", "Color.White.copy(alpha = 0.68f)")
toolbar = toolbar.replace('BarIcon(Icons.Outlined.RestartAlt, Tr.t("Reset"), Color(0xFF30363E), Color(0xFFE1E5EA), onClick = onReset)',
                          'BarIcon(Icons.Outlined.RestartAlt, Tr.t("Reset"), ButtonDark, Color.White, onClick = onReset)')
write(toolbar_rel, toolbar)

# D. Add a dedicated in-game crouch/SHIFT toggle beside the left movement keys.
layout_rel = JAVA + "/core/controls/ControlLayoutManager.kt"
layout = read(layout_rel)
sneak_anchor = """            CustomControlButton(id = "key_shift_menu", name = "SHIFT", keyCode = LwjglGlfwKeycode.GLFW_KEY_LEFT_SHIFT,
                isToggle = true, xPercent = 23.5f, yPercent = 91f, widthDp = 58, heightDp = 40,
                opacity = 0.90f, cornerRadiusDp = 10, showMode = ControlShowMode.MENU),"""
sneak_insert = """            CustomControlButton(id = "key_sneak", name = "SHIFT", keyCode = LwjglGlfwKeycode.GLFW_KEY_LEFT_SHIFT,
                isToggle = true, xPercent = 25.5f, yPercent = 78f, widthDp = 58, heightDp = 40,
                opacity = 0.92f, cornerRadiusDp = 10, showMode = ControlShowMode.GAME),
            // Same reachable position is reused for Shift-click when an inventory or menu is open.
            CustomControlButton(id = "key_shift_menu", name = "SHIFT", keyCode = LwjglGlfwKeycode.GLFW_KEY_LEFT_SHIFT,
                isToggle = true, xPercent = 23.5f, yPercent = 91f, widthDp = 58, heightDp = 40,
                opacity = 0.90f, cornerRadiusDp = 10, showMode = ControlShowMode.MENU),"""
layout = once(layout, sneak_anchor, sneak_insert, "add Java crouch control beside WASD movement cluster")

if "private fun before101DefaultButtons()" not in layout:
    marker = "    private fun isUntouchedDefault(list: List<CustomControlButton>): Boolean ="
    helper = """    /** The untouched 0.9.11 default layout, before the separate in-game crouch control was added. */
    private fun before101DefaultButtons(): List<CustomControlButton> =
        getDefaultButtons().filter { it.id != "key_sneak" }

"""
    if marker not in layout:
        raise SystemExit("0.9.11 layout migration predicate anchor was not found.")
    layout = layout.replace(marker, helper + marker, 1)

pred_start = layout.find("    private fun isUntouchedDefault(list: List<CustomControlButton>): Boolean =")
signature_end = layout.find("\n", pred_start)
if pred_start < 0 or signature_end < 0:
    raise SystemExit("Could not read default layout migration signature.")
expression_start = signature_end + 1
expression_end = layout.find("\n", expression_start)
if expression_end < 0:
    raise SystemExit("Could not read default layout migration expression.")
predicate = layout[expression_start:expression_end]
if "before101DefaultButtons()" not in predicate:
    if "oldJoystickDefaultButtons()" not in predicate:
        raise SystemExit("0.9.11 default layout predicate anchor is missing.")
    predicate += " || list == before101DefaultButtons()"
    layout = layout[:expression_start] + predicate + layout[expression_end:]

if 'id = "key_sneak"' not in layout or 'showMode = ControlShowMode.GAME' not in layout:
    raise SystemExit("New default Java crouch key is missing.")
if "before101DefaultButtons()" not in predicate:
    raise SystemExit("0.9.11 default layout migration guard is missing.")
write(layout_rel, layout)

# E. English translations for the new Russian headings, labels and key-picker tabs.
translations = [
    ("НАСТРОЙКА КНОПКИ", "BUTTON SETTINGS"),
    ("КНОПКА", "BUTTON"),
    ("СИСТЕМНАЯ", "SYSTEM"),
    ("ДЖОЙСТИК", "JOYSTICK"),
    ("ПРОКРУТКА", "SCROLL"),
    ("МЫШЬ", "MOUSE"),
    ("КЛАВИША", "KEY"),
    ("ОБЩЕЕ", "GENERAL"),
    ("РАЗМЕР", "SIZE"),
    ("ВИД", "STYLE"),
    ("КЛАВИШИ", "KEYS"),
    ("МАКРОС", "MACROS"),
    ("КЛАВИАТУРА", "KEYBOARD"),
    ("НАВИГАЦИЯ", "NAVIGATION"),
    ("ВТОРАЯ КЛАВИША", "SECOND KEY"),
    ("ВЫБЕРИ КЛАВИШУ", "CHOOSE A KEY"),
    ("Срабатывает вместе с основной клавишей", "Triggered together with the primary key"),
    ("Нажми нужную клавишу", "Tap the key you want"),
    ("Закрыть", "Close"),
    ("ИЗОБРАЖЕНИЕ НА КНОПКЕ", "IMAGE ON BUTTON"),
    ("ЗАГРУЗИТЬ ИЗОБРАЖЕНИЕ", "UPLOAD IMAGE"),
    ("ЗАМЕНИТЬ ИЗОБРАЖЕНИЕ", "REPLACE IMAGE"),
    ("УДАЛИТЬ ИЗОБРАЖЕНИЕ", "REMOVE IMAGE"),
    ("Задай имя кнопки и выбери, когда она должна появляться.", "Set the button name and choose when it should appear."),
    ("Измени размер кнопки и перетащи её в нужное место.", "Change the button size and drag it into position."),
    ("Настрой прозрачность, форму, цвет или фотографию кнопки.", "Set the button opacity, shape, color or image."),
    ("Выбери клавишу клавиатуры или действие мыши.", "Choose a keyboard key or mouse action."),
    ("Загрузи картинку для этой кнопки. Она заменит подпись клавиши, но само действие останется прежним.", "Upload an image for this button. It replaces the key label while keeping the same action."),
    ("Изображение добавлено на кнопку", "Image added to the button"),
    ("Не удалось загрузить фото. Выбери другое изображение.", "Could not load the image. Choose a different one.")
]
dictionary_rel = "src/main/assets/bl_en_ui.tsv"
dictionary_path = APP / dictionary_rel
dictionary_source = ROOT / "BL-CLIENT-ANDROID/assets/bl_en_ui.tsv"
if dictionary_path.is_file():
    dictionary = dictionary_path.read_text(encoding="utf-8")
elif dictionary_source.is_file():
    dictionary = dictionary_source.read_text(encoding="utf-8")
else:
    raise SystemExit("English UI dictionary source is missing.")
existing_keys = {line.split("\t", 1)[0] for line in dictionary.splitlines() if "\t" in line}
additions = [f"{ru}\t{en}" for ru, en in translations if ru not in existing_keys]
if additions:
    if not dictionary.endswith("\n"):
        dictionary += "\n"
    dictionary += "\n".join(additions) + "\n"
dictionary_path.parent.mkdir(parents=True, exist_ok=True)
dictionary_path.write_text(dictionary, encoding="utf-8")

# F. Static source checks.
assert 'id = "key_sneak"' in layout
assert 'showMode = ControlShowMode.GAME' in layout
assert 'before101DefaultButtons()' in predicate
assert 'НАСТРОЙКА КНОПКИ' in dialog
assert 'bindingLabel' in dialog
assert 'НАВИГАЦИЯ' in picker and 'КЛАВИАТУРА' in picker
assert 'NuxColors.Yellow' not in picker
assert 'private val Gold = Color.White' in toolbar
for ru, en in translations:
    if f"{ru}\t{en}" not in dictionary:
        raise SystemExit("Missing English translation: " + ru)
print("BL-Client 1.0.1: redesigned key settings and picker, monochrome editor controls, Russian/English labels, and dedicated game crouch toggle added to the Java touch layout.")
