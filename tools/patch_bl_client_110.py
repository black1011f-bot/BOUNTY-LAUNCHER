#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.9: reorganized settings, Russian localization, and Minecraft sound controls."""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    p = APP / rel
    if not p.is_file():
        raise SystemExit("1.0.9 required source is missing: " + rel)
    return p.read_text(encoding="utf-8")

def write(rel: str, value: str) -> None:
    p = APP / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(value, encoding="utf-8")

def once(source: str, old: str, new: str, label: str) -> str:
    n = source.count(old)
    if n == 0 and new in source:
        return source
    if n != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {n}")
    return source.replace(old, new, 1)

# A. Install persistent sound settings.
sound_source = ROOT / "BL-CLIENT-ANDROID/BLSoundPrefs.kt"
if not sound_source.is_file() or sound_source.stat().st_size < 1800:
    raise SystemExit("BLSoundPrefs.kt is missing or incomplete.")
sound_rel = JAVA + "/core/settings/BLSoundPrefs.kt"
sound_target = APP / sound_rel
sound_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(sound_source, sound_target)

# B. Add Russian to the existing language selector and load the Russian dictionary.
tr_rel = JAVA + "/ui/i18n/Tr.kt"
tr = read(tr_rel)
if 'const val RU = "ru"' not in tr:
    tr, n = re.subn(r'(\s*const val EN = "en"\s*\n)', r'\1    const val RU = "ru"\n', tr, count=1)
    if n != 1:
        raise SystemExit("Could not add Russian language constant to Tr.kt.")
m = re.search(r'(private\s+val\s+DICTIONARY_LANGS\s*=\s*setOf\()(.*?)(\))', tr, re.S)
if not m:
    raise SystemExit("Could not locate the language dictionary set in Tr.kt.")
if "RU" not in m.group(2):
    items = re.sub(r'\bEN\b', 'EN, RU', m.group(2), count=1)
    tr = tr[:m.start()] + m.group(1) + items + m.group(3) + tr[m.end():]

write(tr_rel, tr)

ru_source = ROOT / "BL-CLIENT-ANDROID/assets/lang/ru/01_bl_client_settings.tsv"
if not ru_source.is_file() or ru_source.stat().st_size < 1000:
    raise SystemExit("Russian settings dictionary is missing or incomplete.")
ru_target = APP / "src/main/assets/lang/ru/01_bl_client_settings.tsv"
ru_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(ru_source, ru_target)

en_source = ROOT / "BL-CLIENT-ANDROID/assets/lang/en/02_bl_client_settings.tsv"
if not en_source.is_file() or en_source.stat().st_size < 1000:
    raise SystemExit("English BOUNTY settings dictionary is missing or incomplete.")
en_target = APP / "src/main/assets/lang/en/02_bl_client_settings.tsv"
en_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(en_source, en_target)

# Keep the Russian-to-English BOUNTY dictionary in sync for BL-owned UI strings.
en_ui_source = ROOT / "BL-CLIENT-ANDROID/assets/bl_en_ui.tsv"
if not en_ui_source.is_file():
    raise SystemExit("bl_en_ui.tsv source is missing.")
en_ui_target = APP / "src/main/assets/bl_en_ui.tsv"
en_ui_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(en_ui_source, en_ui_target)

# C. Reorganize Java Game settings: performance/graphics live in FPS; Game keeps recording/streaming and advanced.
settings_rel = JAVA + "/ui/screens/SettingsScreen.kt"
settings = read(settings_rel)
# C. Keep only recording/streaming and advanced settings in Game. The unified FPS screen owns graphics.
settings = re.sub(
    r'^\s*Icons\.Outlined\.[A-Za-z0-9_]+ to "(?:Performa|Grafis)",\s*\n',
    '',
    settings,
    flags=re.MULTILINE
)
def optional_replace(source: str, old: str, new: str, label: str) -> str:
    if old in source:
        return source.replace(old, new, 1)
    return source

settings = optional_replace(
    settings,
    'SettingsPage("Game › Performa", searching || (section == 0 && gameTab == 0))',
    'SettingsPage("Game › Performa", false)',
    "move Java performance page out of Settings"
)
settings = optional_replace(
    settings,
    'SettingsPage("Game › Grafis", searching || (section == 0 && gameTab == 1))',
    'SettingsPage("Game › Grafis", false)',
    "move Java graphics page out of Settings"
)
settings = optional_replace(
    settings,
    'SettingsPage("Game › Rekam & Streamer", searching || (section == 0 && gameTab == 2))',
    'SettingsPage("Game › Rekam & Streamer", searching || (section == 0 && gameTab == 0))',
    "recording tab index"
)
settings = optional_replace(
    settings,
    'SettingsPage("Game › Lanjutan", searching || (section == 0 && gameTab == 3))',
    'SettingsPage("Game › Lanjutan", searching || (section == 0 && gameTab == 1))',
    "advanced tab index"
)

# D. Add a dedicated Sound category with separate master/music/environment/effect channels.
settings = once(
    settings,
    '    var appLanguage by remember { mutableStateOf(Tr.choice) }',
    '    var soundConfig by remember(context) { mutableStateOf(BLSoundPrefs.load(context)) }\n'
    '    fun updateSound(next: BLSoundConfig) {\n'
    '        soundConfig = next\n'
    '        BLSoundPrefs.save(context, next)\n'
    '    }\n'
    '    var appLanguage by remember { mutableStateOf(Tr.choice) }',
    "sound settings state"
)
if 'import com.israadev.nuxlauncher.core.settings.BLSoundPrefs' not in settings:
    settings = once(
        settings,
        'import com.israadev.nuxlauncher.core.settings.SettingsManager\n',
        'import com.israadev.nuxlauncher.core.settings.SettingsManager\n'
        'import com.israadev.nuxlauncher.core.settings.BLSoundPrefs\n'
        'import com.israadev.nuxlauncher.core.settings.BLSoundConfig\n',
        "sound settings imports"
    )

if 'Tr.RU to "Русский"' not in settings:
    language_anchor = re.search(r'^\s*Tr\.EN.*$', settings, re.MULTILINE)
    if language_anchor is None:
        language_anchor = re.search(r'^\s*Tr\.ID.*$', settings, re.MULTILINE)
    if language_anchor is None:
        raise SystemExit("Could not locate a stable language selector anchor.")
    existing_line = language_anchor.group(0).rstrip()
    if not existing_line.endswith(","):
        existing_line += ","
    settings = settings[:language_anchor.start()] + existing_line + "\n        Tr.RU to "Русский"," + settings[language_anchor.end():]

sound_category = '        Triple(5, "Звук", Icons.Outlined.VolumeUp)'
if sound_category not in settings:
    category_anchors = (
        '        Triple(2, "Tampilan", Icons.Outlined.Image),\n',
        '        Triple(1, "Kontrol", Icons.Outlined.SportsEsports),\n',
        '        Triple(4, "Rust", Icons.Outlined.Memory),\n'
    )
    for category_anchor in category_anchors:
        if category_anchor in settings:
            settings = settings.replace(category_anchor, category_anchor + sound_category + "\n", 1)
            break
    else:
        raise SystemExit("Could not locate a stable category anchor for Sound.")

sound_page = r"""
                        // ===================== BOUNTY SOUND =====================
                        SettingsPage("Звук", searching || section == 5) {
                            SettingsGroup("Общая громкость") {
                                SettingSliderRow(
                                    title = "Общая громкость",
                                    desc = "Уровень всех звуков Minecraft. Ноль полностью отключает звук игры.",
                                    valueText = "${soundConfig.master}%",
                                    value = soundConfig.master.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(master = it.roundToInt())) }
                                )
                            }
                            SettingsGroup("Музыка и окружение") {
                                SettingSliderRow(
                                    title = "Музыка",
                                    desc = "Фоновая музыка Minecraft.",
                                    valueText = "${soundConfig.music}%",
                                    value = soundConfig.music.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(music = it.roundToInt())) }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Погода",
                                    desc = "Дождь, гроза и другие погодные звуки.",
                                    valueText = "${soundConfig.weather}%",
                                    value = soundConfig.weather.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(weather = it.roundToInt())) }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Окружение",
                                    desc = "Пещеры, ветер, вода и звуки окружающей среды.",
                                    valueText = "${soundConfig.ambient}%",
                                    value = soundConfig.ambient.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(ambient = it.roundToInt())) }
                                )
                            }
                            SettingsGroup("Звуки игры") {
                                SettingSliderRow(
                                    title = "Блоки и предметы",
                                    desc = "Шаги, разрушение, установка и использование предметов.",
                                    valueText = "${soundConfig.blocks}%",
                                    value = soundConfig.blocks.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(blocks = it.roundToInt())) }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Враждебные существа",
                                    desc = "Звуки зомби, скелетов и других враждебных мобов.",
                                    valueText = "${soundConfig.hostile}%",
                                    value = soundConfig.hostile.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(hostile = it.roundToInt())) }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Мирные существа",
                                    desc = "Животные, жители и другие нейтральные существа.",
                                    valueText = "${soundConfig.neutral}%",
                                    value = soundConfig.neutral.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(neutral = it.roundToInt())) }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Игроки",
                                    desc = "Звуки действий других игроков.",
                                    valueText = "${soundConfig.players}%",
                                    value = soundConfig.players.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(players = it.roundToInt())) }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Голос",
                                    desc = "Голосовые и разговорные звуки, если их поддерживает установленный контент.",
                                    valueText = "${soundConfig.voice}%",
                                    value = soundConfig.voice.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(voice = it.roundToInt())) }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Музыкальные блоки",
                                    desc = "Нотные блоки и проигрыватели пластинок.",
                                    valueText = "${soundConfig.records}%",
                                    value = soundConfig.records.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(records = it.roundToInt())) }
                                )
                            }
                            SettingActionRow(
                                title = "Сбросить уровни звука",
                                desc = "Вернуть стандартные значения всех каналов.",
                                actionLabel = "Сбросить",
                                onClick = { updateSound(BLSoundConfig()) }
                            )
                        }

"""
settings = once(
    settings,
    '                        // ===================== KONTROL =====================',
    sound_page + '                        // ===================== KONTROL =====================',
    "insert Sound settings page"
)
write(settings_rel, settings)

# E. Apply sound levels to Minecraft's real options.txt alongside the existing FPS/graphics options.
game_rel = JAVA + "/GameActivity.kt"
game = read(game_rel)
sound_import = "import com.israadev.nuxlauncher.core.settings.BLSoundPrefs"
if sound_import not in game:
    anchor = "import com.israadev.nuxlauncher.core.settings.BLGraphicsPrefs\n"
    game = once(game, anchor, anchor + sound_import + "\n", "sound preferences GameActivity import")
apply_anchor = """                    BLGraphicsPrefs.applyToOptions(this@GameActivity) { key, value ->
                        MCOptions.set(key, value)
                    }
"""
sound_apply = apply_anchor + """
                    BLSoundPrefs.applyToOptions(this@GameActivity) { key, value ->
                        MCOptions.set(key, value)
                    }
"""
if sound_apply not in game:
    game = once(game, apply_anchor, sound_apply, "apply sound levels before Minecraft starts")
write(game_rel, game)

# F. Copy a Russian dictionary into the app's normal Tr translator and validate the settings flow.
dictionary = ru_source.read_text(encoding="utf-8")
for required in (
    "Kontrol\tУправление",
    "Tampilan\tВнешний вид",
    "Общая громкость",
    "Клавиатура и мышь",
    "Сенсорное управление",
):
    if required not in dictionary:
        raise SystemExit("Russian settings dictionary is missing: " + required)
for required in (
    'SettingsPage("Звук", searching || section == 5)',
    "BLSoundPrefs.save(context, next)",
    'SettingsPage("Game › Grafis", false)',
    'SettingsPage("Game › Performa", false)',
):
    if required not in settings:
        raise SystemExit("Settings reorganization assertion failed: " + required)
for required in (
    'setOption("soundCategory_master"',
    'setOption("soundCategory_music"',
    'setOption("soundCategory_block"',
    'setOption("soundCategory_hostile"',
    'setOption("soundCategory_record"',
):
    if required not in sound_target.read_text(encoding="utf-8"):
        raise SystemExit("Sound option mapping missing: " + required)
if "BLSoundPrefs.applyToOptions(this@GameActivity)" not in game:
    raise SystemExit("Sound options are not connected to the Minecraft launch path.")

print("BOUNTY CLIENT 1.0.9: Game tabs simplified, sound category added, sound channels persist and apply to Minecraft, Russian locale registered.")
, settings, re.MULTILINE)
    if language_anchor is None:
        language_anchor = re.search(r'^\s*Tr\.ID\s+to\s+"[^"]+",\s*
sound_category = '        Triple(5, "Звук", Icons.Outlined.VolumeUp)'
if sound_category not in settings:
    category_anchors = (
        '        Triple(2, "Tampilan", Icons.Outlined.Image),\n',
        '        Triple(1, "Kontrol", Icons.Outlined.SportsEsports),\n',
        '        Triple(4, "Rust", Icons.Outlined.Memory),\n'
    )
    for category_anchor in category_anchors:
        if category_anchor in settings:
            settings = settings.replace(category_anchor, category_anchor + sound_category + "\n", 1)
            break
    else:
        raise SystemExit("Could not locate a stable category anchor for Sound.")

sound_page = r"""
                        // ===================== BOUNTY SOUND =====================
                        SettingsPage("Звук", searching || section == 5) {
                            SettingsGroup("Общая громкость") {
                                SettingSliderRow(
                                    title = "Общая громкость",
                                    desc = "Уровень всех звуков Minecraft. Ноль полностью отключает звук игры.",
                                    valueText = "${soundConfig.master}%",
                                    value = soundConfig.master.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(master = it.roundToInt())) }
                                )
                            }
                            SettingsGroup("Музыка и окружение") {
                                SettingSliderRow(
                                    title = "Музыка",
                                    desc = "Фоновая музыка Minecraft.",
                                    valueText = "${soundConfig.music}%",
                                    value = soundConfig.music.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(music = it.roundToInt())) }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Погода",
                                    desc = "Дождь, гроза и другие погодные звуки.",
                                    valueText = "${soundConfig.weather}%",
                                    value = soundConfig.weather.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(weather = it.roundToInt())) }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Окружение",
                                    desc = "Пещеры, ветер, вода и звуки окружающей среды.",
                                    valueText = "${soundConfig.ambient}%",
                                    value = soundConfig.ambient.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(ambient = it.roundToInt())) }
                                )
                            }
                            SettingsGroup("Звуки игры") {
                                SettingSliderRow(
                                    title = "Блоки и предметы",
                                    desc = "Шаги, разрушение, установка и использование предметов.",
                                    valueText = "${soundConfig.blocks}%",
                                    value = soundConfig.blocks.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(blocks = it.roundToInt())) }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Враждебные существа",
                                    desc = "Звуки зомби, скелетов и других враждебных мобов.",
                                    valueText = "${soundConfig.hostile}%",
                                    value = soundConfig.hostile.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(hostile = it.roundToInt())) }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Мирные существа",
                                    desc = "Животные, жители и другие нейтральные существа.",
                                    valueText = "${soundConfig.neutral}%",
                                    value = soundConfig.neutral.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(neutral = it.roundToInt())) }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Игроки",
                                    desc = "Звуки действий других игроков.",
                                    valueText = "${soundConfig.players}%",
                                    value = soundConfig.players.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(players = it.roundToInt())) }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Голос",
                                    desc = "Голосовые и разговорные звуки, если их поддерживает установленный контент.",
                                    valueText = "${soundConfig.voice}%",
                                    value = soundConfig.voice.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(voice = it.roundToInt())) }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Музыкальные блоки",
                                    desc = "Нотные блоки и проигрыватели пластинок.",
                                    valueText = "${soundConfig.records}%",
                                    value = soundConfig.records.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(records = it.roundToInt())) }
                                )
                            }
                            SettingActionRow(
                                title = "Сбросить уровни звука",
                                desc = "Вернуть стандартные значения всех каналов.",
                                actionLabel = "Сбросить",
                                onClick = { updateSound(BLSoundConfig()) }
                            )
                        }

"""
settings = once(
    settings,
    '                        // ===================== KONTROL =====================',
    sound_page + '                        // ===================== KONTROL =====================',
    "insert Sound settings page"
)
write(settings_rel, settings)

# E. Apply sound levels to Minecraft's real options.txt alongside the existing FPS/graphics options.
game_rel = JAVA + "/GameActivity.kt"
game = read(game_rel)
sound_import = "import com.israadev.nuxlauncher.core.settings.BLSoundPrefs"
if sound_import not in game:
    anchor = "import com.israadev.nuxlauncher.core.settings.BLGraphicsPrefs\n"
    game = once(game, anchor, anchor + sound_import + "\n", "sound preferences GameActivity import")
apply_anchor = """                    BLGraphicsPrefs.applyToOptions(this@GameActivity) { key, value ->
                        MCOptions.set(key, value)
                    }
"""
sound_apply = apply_anchor + """
                    BLSoundPrefs.applyToOptions(this@GameActivity) { key, value ->
                        MCOptions.set(key, value)
                    }
"""
if sound_apply not in game:
    game = once(game, apply_anchor, sound_apply, "apply sound levels before Minecraft starts")
write(game_rel, game)

# F. Copy a Russian dictionary into the app's normal Tr translator and validate the settings flow.
dictionary = ru_source.read_text(encoding="utf-8")
for required in (
    "Kontrol\tУправление",
    "Tampilan\tВнешний вид",
    "Общая громкость",
    "Клавиатура и мышь",
    "Сенсорное управление",
):
    if required not in dictionary:
        raise SystemExit("Russian settings dictionary is missing: " + required)
for required in (
    'SettingsPage("Звук", searching || section == 5)',
    "BLSoundPrefs.save(context, next)",
    'SettingsPage("Game › Grafis", false)',
    'SettingsPage("Game › Performa", false)',
):
    if required not in settings:
        raise SystemExit("Settings reorganization assertion failed: " + required)
for required in (
    'setOption("soundCategory_master"',
    'setOption("soundCategory_music"',
    'setOption("soundCategory_block"',
    'setOption("soundCategory_hostile"',
    'setOption("soundCategory_record"',
):
    if required not in sound_target.read_text(encoding="utf-8"):
        raise SystemExit("Sound option mapping missing: " + required)
if "BLSoundPrefs.applyToOptions(this@GameActivity)" not in game:
    raise SystemExit("Sound options are not connected to the Minecraft launch path.")

print("BOUNTY CLIENT 1.0.9: Game tabs simplified, sound category added, sound channels persist and apply to Minecraft, Russian locale registered.")
, settings, re.MULTILINE)
    if language_anchor is None:
        raise SystemExit("Could not locate a stable language selector anchor.")
    settings = settings[:language_anchor.end()] + '\n        Tr.RU to "Русский",' + settings[language_anchor.end():]

sound_category = '        Triple(5, "Звук", Icons.Outlined.VolumeUp)'
if sound_category not in settings:
    category_anchors = (
        '        Triple(2, "Tampilan", Icons.Outlined.Image),\n',
        '        Triple(1, "Kontrol", Icons.Outlined.SportsEsports),\n',
        '        Triple(4, "Rust", Icons.Outlined.Memory),\n'
    )
    for category_anchor in category_anchors:
        if category_anchor in settings:
            settings = settings.replace(category_anchor, category_anchor + sound_category + "\n", 1)
            break
    else:
        raise SystemExit("Could not locate a stable category anchor for Sound.")

sound_page = r"""
                        // ===================== BOUNTY SOUND =====================
                        SettingsPage("Звук", searching || section == 5) {
                            SettingsGroup("Общая громкость") {
                                SettingSliderRow(
                                    title = "Общая громкость",
                                    desc = "Уровень всех звуков Minecraft. Ноль полностью отключает звук игры.",
                                    valueText = "${soundConfig.master}%",
                                    value = soundConfig.master.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(master = it.roundToInt())) }
                                )
                            }
                            SettingsGroup("Музыка и окружение") {
                                SettingSliderRow(
                                    title = "Музыка",
                                    desc = "Фоновая музыка Minecraft.",
                                    valueText = "${soundConfig.music}%",
                                    value = soundConfig.music.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(music = it.roundToInt())) }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Погода",
                                    desc = "Дождь, гроза и другие погодные звуки.",
                                    valueText = "${soundConfig.weather}%",
                                    value = soundConfig.weather.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(weather = it.roundToInt())) }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Окружение",
                                    desc = "Пещеры, ветер, вода и звуки окружающей среды.",
                                    valueText = "${soundConfig.ambient}%",
                                    value = soundConfig.ambient.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(ambient = it.roundToInt())) }
                                )
                            }
                            SettingsGroup("Звуки игры") {
                                SettingSliderRow(
                                    title = "Блоки и предметы",
                                    desc = "Шаги, разрушение, установка и использование предметов.",
                                    valueText = "${soundConfig.blocks}%",
                                    value = soundConfig.blocks.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(blocks = it.roundToInt())) }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Враждебные существа",
                                    desc = "Звуки зомби, скелетов и других враждебных мобов.",
                                    valueText = "${soundConfig.hostile}%",
                                    value = soundConfig.hostile.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(hostile = it.roundToInt())) }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Мирные существа",
                                    desc = "Животные, жители и другие нейтральные существа.",
                                    valueText = "${soundConfig.neutral}%",
                                    value = soundConfig.neutral.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(neutral = it.roundToInt())) }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Игроки",
                                    desc = "Звуки действий других игроков.",
                                    valueText = "${soundConfig.players}%",
                                    value = soundConfig.players.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(players = it.roundToInt())) }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Голос",
                                    desc = "Голосовые и разговорные звуки, если их поддерживает установленный контент.",
                                    valueText = "${soundConfig.voice}%",
                                    value = soundConfig.voice.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(voice = it.roundToInt())) }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Музыкальные блоки",
                                    desc = "Нотные блоки и проигрыватели пластинок.",
                                    valueText = "${soundConfig.records}%",
                                    value = soundConfig.records.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = { updateSound(soundConfig.copy(records = it.roundToInt())) }
                                )
                            }
                            SettingActionRow(
                                title = "Сбросить уровни звука",
                                desc = "Вернуть стандартные значения всех каналов.",
                                actionLabel = "Сбросить",
                                onClick = { updateSound(BLSoundConfig()) }
                            )
                        }

"""
settings = once(
    settings,
    '                        // ===================== KONTROL =====================',
    sound_page + '                        // ===================== KONTROL =====================',
    "insert Sound settings page"
)
write(settings_rel, settings)

# E. Apply sound levels to Minecraft's real options.txt alongside the existing FPS/graphics options.
game_rel = JAVA + "/GameActivity.kt"
game = read(game_rel)
sound_import = "import com.israadev.nuxlauncher.core.settings.BLSoundPrefs"
if sound_import not in game:
    anchor = "import com.israadev.nuxlauncher.core.settings.BLGraphicsPrefs\n"
    game = once(game, anchor, anchor + sound_import + "\n", "sound preferences GameActivity import")
apply_anchor = """                    BLGraphicsPrefs.applyToOptions(this@GameActivity) { key, value ->
                        MCOptions.set(key, value)
                    }
"""
sound_apply = apply_anchor + """
                    BLSoundPrefs.applyToOptions(this@GameActivity) { key, value ->
                        MCOptions.set(key, value)
                    }
"""
if sound_apply not in game:
    game = once(game, apply_anchor, sound_apply, "apply sound levels before Minecraft starts")
write(game_rel, game)

# F. Copy a Russian dictionary into the app's normal Tr translator and validate the settings flow.
dictionary = ru_source.read_text(encoding="utf-8")
for required in (
    "Kontrol\tУправление",
    "Tampilan\tВнешний вид",
    "Общая громкость",
    "Клавиатура и мышь",
    "Сенсорное управление",
):
    if required not in dictionary:
        raise SystemExit("Russian settings dictionary is missing: " + required)
for required in (
    'SettingsPage("Звук", searching || section == 5)',
    "BLSoundPrefs.save(context, next)",
    'SettingsPage("Game › Grafis", false)',
    'SettingsPage("Game › Performa", false)',
):
    if required not in settings:
        raise SystemExit("Settings reorganization assertion failed: " + required)
for required in (
    'setOption("soundCategory_master"',
    'setOption("soundCategory_music"',
    'setOption("soundCategory_block"',
    'setOption("soundCategory_hostile"',
    'setOption("soundCategory_record"',
):
    if required not in sound_target.read_text(encoding="utf-8"):
        raise SystemExit("Sound option mapping missing: " + required)
if "BLSoundPrefs.applyToOptions(this@GameActivity)" not in game:
    raise SystemExit("Sound options are not connected to the Minecraft launch path.")

print("BOUNTY CLIENT 1.0.9: Game tabs simplified, sound category added, sound channels persist and apply to Minecraft, Russian locale registered.")
