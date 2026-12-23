#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.11: stable two-language translation and BL-Menu localization."""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("1.0.11 required source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, content: str) -> None:
    path = APP / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

def merge_tsv(path: Path, entries: list[tuple[str, str]]) -> None:
    if not path.is_file():
        raise SystemExit("Missing translation dictionary: " + str(path.relative_to(ROOT)))
    lines = path.read_text(encoding="utf-8").splitlines()
    for key, value in entries:
        replacement = key + "\t" + value
        found = False
        for i, line in enumerate(lines):
            if line.partition("\t")[0] == key:
                lines[i] = replacement
                found = True
        if not found:
            lines.append(replacement)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

# A. Use exact phrase dictionaries only. Word-by-word translation used to remove
# articles and alter grammar when a complete phrase was missing from the catalog.
tr_rel = JAVA + "/ui/i18n/Tr.kt"
tr = read(tr_rel)

tr = re.sub(
    r"private val DICTIONARY_LANGS = setOf\([^\n]*\)",
    "private val DICTIONARY_LANGS = setOf(RU, EN)",
    tr,
    count=1
)
if "private val DICTIONARY_LANGS = setOf(RU, EN)" not in tr:
    raise SystemExit("Could not restrict the language dictionary set to RU/EN.")

tr = tr.replace("var effective: String = ID", "var effective: String = RU", 1)

start = tr.find("    fun t(text: String): String {")
end = tr.find("\n\n    private fun normalize", start)
if start < 0 or end < 0:
    raise SystemExit("The central text translation function was not found.")
new_translate = """    fun t(text: String): String {
        if (text.isEmpty()) return text
        return when (effective) {
            RU -> {
                // Upstream screens are authored in Indonesian: normalize them through the
                // English catalog, then use the exact English -> Russian phrase dictionary.
                val english = englishSourceTranslator?.translate(text) ?: text
                translator?.translate(english) ?: english
            }
            EN -> {
                // Upstream phrases use Indonesian -> English; BL-authored UI uses Russian -> English.
                val sourceTranslation = translator?.translate(text) ?: text
                if (sourceTranslation != text) sourceTranslation
                else englishUiTranslator?.translate(text) ?: text
            }
            else -> text
        }
    }"""
tr = tr[:start] + new_translate + tr[end:]

# The previous RU/EN normalizer was added in 1.0.10. Keep it exact and reject old saved IDs.
normalize_start = tr.find("    private fun normalize(value: String?): String =")
resolve_start = tr.find("    private fun resolve(c: String): String {", normalize_start)
apply_start = tr.find("    private fun apply(context: Context) {", resolve_start)
if min(normalize_start, resolve_start, apply_start) < 0:
    raise SystemExit("Language normalization block is incomplete.")
tr = (
    tr[:normalize_start]
    + """    private fun normalize(value: String?): String = when (value) {
        RU, EN -> value
        else -> DEFAULT_CHOICE
    }

    private fun resolve(c: String): String = if (c == EN) EN else RU

"""
    + tr[apply_start:]
)

# Remove the unsafe single-word fallback glossary completely.
fallback_start = tr.find("    /** Fallback glossary")
if fallback_start < 0:
    fallback_start = tr.find("    private val EN_RU_WORDS")
if fallback_start >= 0:
    object_end = tr.rfind("\n}")
    if object_end < fallback_start:
        raise SystemExit("Could not safely remove the legacy word translation fallback.")
    tr = tr[:fallback_start] + tr[object_end:]

for required in (
    "private fun normalize(value: String?): String = when (value)",
    "RU, EN -> value",
    "private fun resolve(c: String): String = if (c == EN) EN else RU",
    "englishUiTranslator?.translate(text) ?: text",
):
    if required not in tr:
        raise SystemExit("Two-language translator assertion failed: " + required)
for forbidden in ("EN_RU_WORDS", "translateEnglishFallback", "Tr.SYSTEM to", "Tr.ID to"):
    if forbidden in tr:
        raise SystemExit("Legacy or unsupported translation path remains: " + forbidden)
write(tr_rel, tr)

# B. Fill the English phrase catalog for every B-Menu label and action.
en_ui = ROOT / "BL-CLIENT-ANDROID/assets/bl_en_ui.tsv"
menu_entries = [
    ("Меню", "Menu"),
    ("Главная", "Home"),
    ("Управление", "Controls"),
    ("Экран", "Display"),
    ("Запись", "Recording"),
    ("Ещё", "More"),
    ("Быстрый доступ", "Quick access"),
    ("Настройки игры", "Game settings"),
    ("Открыть настройки BL-Client", "Open BL-Client settings"),
    ("Консоль и логи", "Console & logs"),
    ("Журнал текущего запуска Minecraft", "Minecraft session log"),
    ("Клавиша меню", "Menu hotkey"),
    ("Нажми новую клавишу…", "Press a new key..."),
    ("Назначить клавишу меню", "Set menu hotkey"),
    ("Сейчас: {0}", "Current: {0}"),
    ("Назначенная клавиша сохраняется между запусками.", "The assigned key is saved between sessions."),
    ("Открыть клавиатуру", "Open keyboard"),
    ("Показать экранную клавиатуру", "Show the on-screen keyboard"),
    ("Скрыть кнопки", "Hide controls"),
    ("Показать кнопки", "Show controls"),
    ("Сенсорные кнопки поверх игрового экрана", "On-screen controls"),
    ("Редактор кнопок", "Control editor"),
    ("Изменить расположение и размер управления", "Adjust the control layout and size"),
    ("Экран и растяжение", "Display & stretch"),
    ("Отключить растяжение", "Disable stretch"),
    ("Включить растяжение", "Enable stretch"),
    ("Сейчас изображение растянуто на весь экран.", "The game image is currently stretched to fill the screen."),
    ("Режим 4:3 растягивает изображение Minecraft на весь экран.", "4:3 mode stretches Minecraft to fill the screen."),
    ("Изменение применяется к игровому изображению, не растягивая элементы системного меню.", "Only the game image is stretched; menu elements keep their proportions."),
    ("Запись экрана", "Screen recording"),
    ("Начать / остановить запись", "Start / stop recording"),
    ("Записать игровой экран Minecraft", "Record the Minecraft game screen"),
    ("Во время работы меню запись автоматически приостанавливается и продолжается после закрытия.", "Recording pauses while this menu is open and resumes when it closes."),
    ("Текущий сеанс", "Current session"),
    ("Выйти из игры", "Exit game"),
    ("Завершить текущий запуск Minecraft", "End the current Minecraft session"),
    ("Закрыть меню", "Close menu"),
    ("Вернуться к игре", "Return to the game"),
    ("BL-Client", "BL-Client")
]
merge_tsv(en_ui, menu_entries)

# Also keep the main launcher dictionaries explicit for the names shared by navigation and dialogs.
ru_ui = ROOT / "BL-CLIENT-ANDROID/assets/bl_ru_ui.tsv"
merge_tsv(ru_ui, [
    ("Menu", "Меню"),
    ("Home", "Главная"),
    ("Controls", "Управление"),
    ("Display", "Экран"),
    ("Recording", "Запись"),
    ("More", "Ещё"),
    ("Game settings", "Настройки игры"),
    ("Console & logs", "Консоль и логи"),
    ("Open keyboard", "Открыть клавиатуру"),
    ("Hide controls", "Скрыть кнопки"),
    ("Show controls", "Показать кнопки"),
    ("Control editor", "Редактор кнопок"),
    ("Exit game", "Выйти из игры"),
    ("Close menu", "Закрыть меню")
])

# C. Copy the completed catalogs to Android assets after the earlier branding stages.
ru_source = ROOT / "BL-CLIENT-ANDROID/assets/bl_ru_ui.tsv"
ru_target = APP / "src/main/assets/lang/ru/bl-client.tsv"
ru_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(ru_source, ru_target)

en_source = ROOT / "BL-CLIENT-ANDROID/assets/lang/en/02_bl_client_settings.tsv"
en_target = APP / "src/main/assets/lang/en/02_bl_client_settings.tsv"
en_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(en_source, en_target)

ru_settings_source = ROOT / "BL-CLIENT-ANDROID/assets/lang/ru/01_bl_client_settings.tsv"
ru_settings_target = APP / "src/main/assets/lang/ru/01_bl_client_settings.tsv"
ru_settings_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(ru_settings_source, ru_settings_target)

en_ui_target = APP / "src/main/assets/bl_en_ui.tsv"
en_ui_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(en_ui, en_ui_target)

# D. Confirm that the entire UI uses the shared translator host and only two choices remain.
settings_rel = JAVA + "/ui/screens/SettingsScreen.kt"
settings = read(settings_rel)
if "Tr.RU to \"Русский\"" not in settings or "Tr.EN to \"English\"" not in settings:
    raise SystemExit("The global language selector must contain Russian and English only.")
if "Tr.SYSTEM to" in settings or "Tr.ID to" in settings or "Tr.ES to" in settings:
    raise SystemExit("Unsupported languages are still present in the global language selector.")

text_wrapper = read(JAVA + "/ui/i18n/AmberText.kt")
if "Tr.t(text)" not in text_wrapper:
    raise SystemExit("The global Compose text translator is not connected.")
main_activity = read("src/main/java/com/israadev/nuxlauncher/MainActivity.kt")
if "AmberLanguageHost" not in main_activity:
    raise SystemExit("The global language host is missing from MainActivity.")

manifest = read("src/main/AndroidManifest.xml")
if 'android:icon="@mipmap/bl_client_launcher_icon"' not in manifest:
    raise SystemExit("Android launcher icon is not set to the BL-Client icon resource.")

for required in (
    "Настройки игры",
    "Консоль и логи",
    "Открыть клавиатуру",
    "Редактор кнопок",
    "Включить растяжение",
    "Начать / остановить запись",
    "Выйти из игры",
    "Закрыть меню",
):
    if required not in en_ui_target.read_text(encoding="utf-8"):
        raise SystemExit("Missing English translation for B-Menu phrase: " + required)

print("BOUNTY CLIENT 1.0.11: native BL-Menu, BL app icon, stable RU/EN phrase translation.")
