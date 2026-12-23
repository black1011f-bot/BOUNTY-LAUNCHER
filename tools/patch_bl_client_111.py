#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.10: rebuild the About Client page and limit language choices to RU/EN."""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("1.0.10 required source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, content: str) -> None:
    path = APP / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)

def matching_brace(source: str, open_index: int) -> int:
    depth = 0
    state = "normal"
    i = open_index
    while i < len(source):
        if state == "normal":
            if source.startswith("//", i):
                state = "line"
                i += 2
                continue
            if source.startswith("/*", i):
                state = "block"
                i += 2
                continue
            if source.startswith('"""', i):
                state = "triple"
                i += 3
                continue
            ch = source[i]
            if ch == '"':
                state = "string"
            elif ch == "'":
                state = "char"
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return i
            i += 1
            continue
        if state == "line":
            if source[i] == "\n":
                state = "normal"
            i += 1
            continue
        if state == "block":
            if source.startswith("*/", i):
                state = "normal"
                i += 2
            else:
                i += 1
            continue
        if state == "triple":
            if source.startswith('"""', i):
                state = "normal"
                i += 3
            else:
                i += 1
            continue
        if state in ("string", "char"):
            ch = source[i]
            if ch == "\\":
                i += 2
            elif (state == "string" and ch == '"') or (state == "char" and ch == "'"):
                state = "normal"
                i += 1
            else:
                i += 1
    raise SystemExit("Unclosed Kotlin block while replacing settings content.")

def replace_braced(source: str, anchor: str, replacement: str, label: str) -> str:
    start = source.find(anchor)
    if start < 0:
        if replacement.strip() in source:
            return source
        raise SystemExit(label + ": block anchor not found.")
    open_index = source.find("{", start + len(anchor) - 1)
    if open_index < 0:
        raise SystemExit(label + ": opening brace not found.")
    close_index = matching_brace(source, open_index)
    return source[:start] + replacement + source[close_index + 1:]

def replace_braced_regex(source: str, pattern: str, replacement: str, label: str) -> str:
    match = re.search(pattern, source)
    if match is None:
        if replacement.strip() in source:
            return source
        raise SystemExit(label + ": block pattern not found.")
    open_index = match.end() - 1
    close_index = matching_brace(source, open_index)
    return source[:match.start()] + replacement + source[close_index + 1:]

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

# A. Replace the old update section with version + live update button only.
update_source = ROOT / "BL-CLIENT-ANDROID/UpdateSettingsSection.kt"
if not update_source.is_file() or update_source.stat().st_size < 3500:
    raise SystemExit("Simplified UpdateSettingsSection.kt is missing or incomplete.")
update_target = APP / JAVA / "ui/components/UpdateSettingsSection.kt"
update_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(update_source, update_target)

# B. The client now exposes only Russian and English. Convert old saved language choices to Russian.
tr_rel = JAVA + "/ui/i18n/Tr.kt"
tr = read(tr_rel)
if 'const val RU = "ru"' not in tr or 'const val EN = "en"' not in tr:
    raise SystemExit("Russian and English language constants must be registered before 1.0.10.")
tr = once(
    tr,
    "const val DEFAULT_CHOICE = SYSTEM",
    "const val DEFAULT_CHOICE = RU",
    "set Russian as the default client language"
)
old_normalize = """private fun normalize(value: String?): String = when {
        value == null -> DEFAULT_CHOICE
        value == SYSTEM || value == ID || value in DICTIONARY_LANGS -> value
        else -> DEFAULT_CHOICE
    }"""
new_normalize = """private fun normalize(value: String?): String = when (value) {
        RU, EN -> value
        else -> DEFAULT_CHOICE
    }"""
tr = once(tr, old_normalize, new_normalize, "restrict supported language choices to RU and EN")
write(tr_rel, tr)

# C. Replace the large legacy About page and remove the old language control from Appearance.
settings_rel = JAVA + "/ui/screens/SettingsScreen.kt"
settings = read(settings_rel)
about_page = """SettingsPage("Tentang", searching || section == 3) {
                            if (!searching) {
                                SettingsGroup("BOUNTY CLIENT") {
                                    UpdateSettingsSection()
                                    SettingDivider()
                                    SettingValueRow(
                                        title = "Bahasa",
                                        desc = "Bahasa tampilan klien. Perubahan langsung diterapkan.",
                                        value = languageOptions.firstOrNull { it.first == appLanguage }?.second ?: "Русский",
                                        onClick = { showLanguageDialog = true }
                                    )
                                }
                            }
                        }"""
settings = replace_braced_regex(
    settings,
    r'SettingsPage\("[^"]+",\s*searching\s*\|\|\s*section\s*==\s*3\)\s*\{',
    about_page,
    "replace the old About page"
)

settings = replace_braced_regex(
    settings,
    r'SettingsGroup\("(?:Bahasa|Язык)"\)\s*\{',
    "",
    "remove the old language row from Appearance"
)

old_language_options = re.search(r'    val languageOptions = listOf\([\s\S]*?\n    \)', settings)
if old_language_options is None:
    raise SystemExit("Language options list was not found.")
new_language_options = """    val languageOptions = listOf(
        Tr.RU to "Русский",
        Tr.EN to "English"
    )"""
settings = settings[:old_language_options.start()] + new_language_options + settings[old_language_options.end():]

# Keep the selected value synchronized with the two supported language IDs.
settings = once(
    settings,
    "    var appLanguage by remember { mutableStateOf(Tr.choice) }",
    "    var appLanguage by remember { mutableStateOf(Tr.choice) }",
    "keep existing language state"
)
if 'title = "Bahasa"' not in settings:
    raise SystemExit("Language picker dialog title is missing.")
write(settings_rel, settings)

# D. Update the translation dictionaries used by the normal launcher translator.
ru_entries = [
    ("Tentang", "О клиенте"),
    ("Versi klien", "Версия клиента"),
    ("Pembaruan", "Проверка обновлений"),
    ("Bahasa", "Язык"),
    ("Bahasa tampilan klien. Perubahan langsung diterapkan.", "Язык интерфейса клиента. Изменения применяются сразу."),
    ("Memeriksa...", "Проверка..."),
    ("Lihat pembaruan", "Открыть обновление"),
    ("Buka", "Открыть"),
    ("Periksa pembaruan", "Проверить обновления"),
    ("Belum diperiksa. Ketuk Periksa pembaruan.", "Проверка ещё не выполнялась. Нажмите «Проверить обновления»."),
    ("Memeriksa pembaruan...", "Проверка обновлений..."),
    ("Sudah versi terbaru. Diperiksa pukul {0}.", "Установлена последняя версия. Проверено в {0}."),
    ("Versi {0} sudah terbit, tetapi APK untuk HP ini ({1}) belum tersedia. Coba lagi nanti.", "Версия {0} уже доступна, но APK для этого телефона ({1}) пока нет. Попробуйте позже."),
    ("Versi {0} tersedia.", "Доступна версия {0}."),
    ("Mengunduh versi {0}... {1}%", "Загрузка версии {0}... {1}%"),
    ("Versi {0} siap dipasang.", "Версия {0} готова к установке."),
    ("Butuh izin memasang aplikasi dari Android.", "Требуется разрешение Android на установку приложений."),
    ("Menunggu konfirmasi pemasangan dari Android...", "Ожидание подтверждения установки Android...")
]
en_entries = [
    ("Tentang", "About client"),
    ("Versi klien", "Client version"),
    ("Pembaruan", "Update check"),
    ("Bahasa", "Language"),
    ("Bahasa tampilan klien. Perubahan langsung diterapkan.", "Client interface language. Changes apply immediately."),
    ("Memeriksa...", "Checking..."),
    ("Lihat pembaruan", "View update"),
    ("Buka", "Open"),
    ("Periksa pembaruan", "Check for updates"),
    ("Belum diperiksa. Ketuk Periksa pembaruan.", "Not checked yet. Tap Check for updates."),
    ("Memeriksa pembaruan...", "Checking for updates..."),
    ("Sudah versi terbaru. Diperiksa pukul {0}.", "You have the latest version. Checked at {0}."),
    ("Versi {0} sudah terbit, tetapi APK untuk HP ini ({1}) belum tersedia. Coba lagi nanti.", "Version {0} is released, but an APK for this device ({1}) is not available yet. Try again later."),
    ("Versi {0} tersedia.", "Version {0} is available."),
    ("Mengunduh versi {0}... {1}%", "Downloading version {0}... {1}%"),
    ("Versi {0} siap dipasang.", "Version {0} is ready to install."),
    ("Butuh izin memasang aplikasi dari Android.", "Android installation permission is required."),
    ("Menunggu konfirmasi pemasangan dari Android...", "Waiting for Android installation confirmation...")
]
merge_tsv(ROOT / "BL-CLIENT-ANDROID/assets/lang/ru/01_bl_client_settings.tsv", ru_entries)
merge_tsv(ROOT / "BL-CLIENT-ANDROID/assets/lang/en/02_bl_client_settings.tsv", en_entries)

# Also keep the BOUNTY Russian-source UI dictionary in sync for BOUNTY-owned labels.
bl_en = ROOT / "BL-CLIENT-ANDROID/assets/bl_en_ui.tsv"
if bl_en.is_file():
    merge_tsv(bl_en, [
        ("О клиенте", "About client"),
        ("Язык интерфейса", "Interface language"),
        ("Язык интерфейса клиента. Изменения применяются сразу.", "Client interface language. Changes apply immediately."),
        ("Текущая версия", "Current version"),
        ("Проверка обновлений", "Update check"),
        ("Проверить обновления", "Check for updates")
    ])

# E. Copy the merged dictionaries after stage 1.0.9 has copied older versions.
ru_source = ROOT / "BL-CLIENT-ANDROID/assets/lang/ru/01_bl_client_settings.tsv"
ru_target = APP / "src/main/assets/lang/ru/01_bl_client_settings.tsv"
ru_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(ru_source, ru_target)

en_source = ROOT / "BL-CLIENT-ANDROID/assets/lang/en/02_bl_client_settings.tsv"
en_target = APP / "src/main/assets/lang/en/02_bl_client_settings.tsv"
en_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(en_source, en_target)

if bl_en.is_file():
    bl_en_target = APP / "src/main/assets/bl_en_ui.tsv"
    bl_en_target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(bl_en, bl_en_target)

# E. Assertions: no old Appearance language control, no legacy About tools, and only RU/EN choices.
for required in (
    'SettingsPage("Tentang", searching || section == 3)',
    'SettingsGroup("BOUNTY CLIENT")',
    "UpdateSettingsSection()",
    'title = "Bahasa"',
    "Tr.RU to \"Русский\"",
    "Tr.EN to \"English\""
):
    if required not in settings:
        raise SystemExit("About page integration assertion failed: " + required)
for removed in (
    'SettingsGroup("Log game")',
    'SettingsGroup("Penyimpanan data")',
    'title = "Bantuan"',
    'title = "Tentang & lisensi"',
    'title = "Reset ke default"',
    'SettingsGroup("Bahasa")'
):
    if removed in settings:
        raise SystemExit("Old About/Appearance content remains: " + removed)
if "Tr.SYSTEM to" in settings or "Tr.ID to" in settings or "Tr.ES to" in settings:
    raise SystemExit("Unsupported language options are still exposed in the selector.")
if "const val DEFAULT_CHOICE = RU" not in tr or "RU, EN -> value" not in tr:
    raise SystemExit("Language defaults and validation were not updated.")
if "Версия клиента" not in ru_target.read_text(encoding="utf-8") or "Client version" not in en_target.read_text(encoding="utf-8"):
    raise SystemExit("The updated RU/EN dictionaries were not copied into Android assets.")

print("BOUNTY CLIENT 1.0.10: About page replaced with current version, live update check and RU/EN selector.")
