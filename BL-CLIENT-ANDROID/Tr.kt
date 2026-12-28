package com.israadev.nuxlauncher.ui.i18n

import android.content.Context
import androidx.compose.runtime.mutableIntStateOf
import java.util.Locale

/**
 * Bahasa tampilan launcher. Teks asli aplikasi berbahasa Indonesia; bahasa lain dimuat dari
 * kamus berkas .tsv di folder assets/lang/<kode>/ (lihat [Translator]). Bahasa Indonesia tidak memuat apa pun
 * dan [t] langsung mengembalikan teksnya, jadi tidak ada beban tambahan untuk pengguna Indonesia.
 *
 * Bahasa bawaan adalah [SYSTEM] ([DEFAULT_CHOICE]) sampai pengguna memilih lain. Pilihan pengguna:
 * [SYSTEM] (ikuti bahasa HP), [ID], [EN], [ES], [VI], [PT], [TH], [ZH], atau [FIL]. Pada pilihan [SYSTEM], HP
 * berbahasa Indonesia memakai Indonesia, HP berbahasa Spanyol, Vietnam, Portugis (Brasil), Thai, Mandarin
 * (semua varian memakai aksara sederhana), atau Filipino (kode "fil" maupun "tl") memakai bahasa itu, dan bahasa lain
 * jatuh ke bahasa Inggris. Bahasa baru cukup ditambah di [DICTIONARY_LANGS] dan folder kamusnya.
 */
object Tr {
    const val SYSTEM = "system"
    const val RU = "ru"
    const val ID = "id"
    const val EN = "en"
    const val ES = "es"
    const val VI = "vi"
    const val PT = "pt"
    const val TH = "th"
    const val ZH = "zh"
    const val FIL = "fil"

    /** Bahasa bawaan: dipakai sampai pengguna memilih sendiri di Pengaturan > Tampilan. */
    const val DEFAULT_CHOICE = RU

    /** Bahasa yang punya kamus di assets/lang/<kode>/ (selain Indonesia, bahasa asli teksnya). */
    private val DICTIONARY_LANGS = setOf(RU, EN, ES, VI, PT, TH, ZH, FIL)

    private const val PREFS_NAME = "amber_launcher_prefs"
    private const val KEY_LANGUAGE = "language"

    /** null = teks asli (Indonesia). */
    @Volatile
    private var translator: Translator? = null

    /** English source dictionary is the bridge from upstream Indonesian strings to the BL Russian dictionary. */
    @Volatile
    private var englishSourceTranslator: Translator? = null

    @Volatile
    private var englishUiTranslator: Translator? = null

    /** Exact English-to-Russian phrase map for labels not present in the upstream Indonesian bridge. */
    @Volatile
    private var englishToRussianUiTranslator: Translator? = null

    /** Pilihan pengguna saat ini: [SYSTEM], [ID], [EN], [ES], [VI], [PT], [TH], [ZH], atau [FIL]. */
    @Volatile
    var choice: String = DEFAULT_CHOICE
        private set

    /** Bahasa yang benar-benar dipakai: [ID], [EN], [ES], [VI], [PT], [TH], [ZH], atau [FIL]. */
    @Volatile
    var effective: String = RU
        private set

    /** Naik setiap kali bahasa berubah. Dibaca hanya di akar UI agar layar digambar ulang sekali. */
    internal val version = mutableIntStateOf(0)

    /** Dipanggil sekali saat proses aplikasi dimulai (tiap proses, termasuk proses game). */
    fun init(context: Context) {
        val saved = try {
            context.applicationContext
                .getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
                .getString(KEY_LANGUAGE, DEFAULT_CHOICE)
        } catch (_: Throwable) {
            DEFAULT_CHOICE
        }
        choice = normalize(saved)
        apply(context)
    }

    /** Mengganti bahasa, menyimpannya, dan membuat seluruh layar menyesuaikan. */
    fun setLanguage(context: Context, newChoice: String) {
        val c = normalize(newChoice)
        if (c == choice) return
        choice = c
        try {
            context.applicationContext
                .getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
                .edit()
                .putString(KEY_LANGUAGE, c)
                .apply()
        } catch (_: Throwable) {
        }
        apply(context)
        version.intValue = version.intValue + 1
    }

    /** Menerjemahkan satu teks. Teks yang tidak ada di kamus dikembalikan apa adanya. */
    fun t(text: String): String {
        if (effective == RU) {
            val english = englishSourceTranslator?.translate(text) ?: text
            val russian = translator?.translate(english) ?: english
            if (russian != english) return russian
            val uiRussian = englishToRussianUiTranslator?.translate(english) ?: english
            return if (uiRussian != english) uiRussian else translateEnglishFallback(english)
        }
        val translated = translator?.translate(text) ?: text
        if (effective == EN && translated == text) return englishUiTranslator?.translate(text) ?: text
        return translated
    }

    private fun normalize(value: String?): String = when {
        value == null -> DEFAULT_CHOICE
        value == SYSTEM || value == ID || value in DICTIONARY_LANGS -> value
        else -> DEFAULT_CHOICE
    }

    private fun resolve(c: String): String {
        if (c == ID || c in DICTIONARY_LANGS) return c
        val lang = Locale.getDefault().language
        return when {
            lang == "in" || lang == "id" -> ID
            lang == "ru" -> RU
            lang == "tl" -> FIL
            lang in DICTIONARY_LANGS -> lang
            else -> RU
        }
    }

    private fun apply(context: Context) {
        val lang = resolve(choice)
        effective = lang
        if (lang == RU) {
            englishSourceTranslator = load(context, EN)
            translator = load(context, RU)
            englishUiTranslator = null
            englishToRussianUiTranslator = loadFlat(context, "bl_ru_ui.tsv")
        } else {
            englishSourceTranslator = null
            translator = if (lang == ID) null else load(context, lang)
            englishUiTranslator = if (lang == EN) loadFlat(context, "bl_en_ui.tsv") else null
            englishToRussianUiTranslator = null
        }
    }

    private fun loadFlat(context: Context, fileName: String): Translator? {
        return try {
            context.applicationContext.assets.open(fileName).bufferedReader(Charsets.UTF_8).use {
                Translator.parse(it.readLines())
            }
        } catch (_: Throwable) {
            null
        }
    }

    private fun load(context: Context, lang: String): Translator? {
        return try {
            val assets = context.applicationContext.assets
            val dir = "lang/$lang"
            val names = (assets.list(dir) ?: emptyArray()).filter { it.endsWith(".tsv") }.sorted()
            if (names.isEmpty()) return null
            val lines = ArrayList<String>(1024)
            for (name in names) {
                assets.open("$dir/$name").bufferedReader(Charsets.UTF_8).use { reader ->
                    reader.forEachLine { lines.add(it) }
                }
            }
            Translator.parse(lines)
        } catch (_: Throwable) {
            null
        }
    }
    /** Fallback glossary for uncommon one-off labels not yet present in the phrase dictionary. */
    private val EN_RU_WORDS = mapOf(
        "close" to "закрыть", "cancel" to "отмена", "delete" to "удалить", "exit" to "выйти",
        "change" to "изменить", "later" to "позже", "settings" to "настройки", "setting" to "настройка",
        "account" to "аккаунт", "accounts" to "аккаунты", "mods" to "моды", "mod" to "мод",
        "profile" to "профиль", "profiles" to "профили", "active" to "активный", "guest" to "гость",
        "skin" to "скин", "cape" to "плащ", "player" to "игрок", "name" to "название",
        "language" to "язык", "display" to "внешний вид", "appearance" to "внешний вид",
        "memory" to "память", "graphics" to "графика", "control" to "управление", "controls" to "управление",
        "performance" to "производительность", "game" to "игра", "launcher" to "лаунчер",
        "minecraft" to "Minecraft", "java" to "Java", "openjdk" to "OpenJDK", "version" to "версия",
        "versions" to "версии", "instance" to "сборка", "instances" to "сборки", "build" to "сборка",
        "builds" to "сборки", "install" to "установить", "installation" to "установка",
        "installed" to "установлено", "installing" to "установка", "download" to "загрузка",
        "downloading" to "загрузка", "loading" to "загрузка", "create" to "создать", "add" to "добавить",
        "save" to "сохранить", "open" to "открыть", "folder" to "папка", "browse" to "каталог",
        "search" to "поиск", "filter" to "фильтр", "sort" to "сортировка", "choose" to "выбрать",
        "select" to "выбрать", "selected" to "выбранный", "all" to "все", "previous" to "предыдущий",
        "next" to "следующий", "back" to "назад", "continue" to "продолжить", "skip" to "пропустить",
        "finish" to "завершить", "retry" to "повторить", "refresh" to "обновить", "update" to "обновить",
        "help" to "помощь", "about" to "о программе", "license" to "лицензия",
        "information" to "информация", "details" to "подробности", "description" to "описание",
        "status" to "состояние", "type" to "тип", "category" to "категория", "source" to "источник",
        "file" to "файл", "files" to "файлы", "data" to "данные", "storage" to "хранилище",
        "space" to "место", "free" to "свободно", "empty" to "пусто", "no" to "нет", "yes" to "да",
        "success" to "успешно", "successful" to "успешно", "failed" to "не удалось", "failure" to "ошибка",
        "error" to "ошибка", "unknown" to "неизвестный", "network" to "сеть", "connection" to "подключение",
        "connect" to "подключить", "online" to "онлайн", "offline" to "офлайн", "local" to "локальный",
        "official" to "официальный", "system" to "система", "browser" to "браузер", "code" to "код",
        "copied" to "скопировано", "copy" to "копировать", "email" to "почта", "password" to "пароль",
        "username" to "имя пользователя", "recommended" to "рекомендуется", "latest" to "последний",
        "default" to "по умолчанию", "automatic" to "автоматический", "auto" to "авто",
        "enabled" to "включено", "disabled" to "отключено", "required" to "требуется",
        "optional" to "необязательно", "available" to "доступно", "unavailable" to "недоступно",
        "compatible" to "совместимый", "incompatible" to "несовместимый", "result" to "результат",
        "results" to "результаты", "item" to "элемент", "items" to "элементы", "project" to "проект",
        "projects" to "проекты", "author" to "автор", "size" to "размер", "date" to "дата", "time" to "время",
        "fps" to "FPS", "ram" to "ОЗУ", "battery" to "батарея", "saver" to "энергосбережение",
        "screen" to "экран", "resolution" to "разрешение", "scale" to "масштаб", "driver" to "драйвер",
        "renderer" to "графический движок", "vulkan" to "Vulkan", "fabric" to "Fabric", "forge" to "Forge",
        "neoforge" to "NeoForge", "modrinth" to "Modrinth", "curseforge" to "CurseForge",
        "microsoft" to "Microsoft", "xbox" to "Xbox", "elyby" to "Ely.by", "android" to "Android",
        "github" to "GitHub", "world" to "мир", "worlds" to "миры", "map" to "карта", "maps" to "карты",
        "texture" to "текстура", "textures" to "текстуры", "shader" to "шейдер", "shaders" to "шейдеры",
        "pack" to "пакет", "packs" to "пакеты", "modpack" to "модпак", "modpacks" to "модпаки",
        "tap" to "нажми", "click" to "нажми", "press" to "нажми", "drag" to "перетащи",
        "swipe" to "проведи", "please" to "пожалуйста", "wait" to "подожди", "try" to "попробуй",
        "again" to "снова", "first" to "сначала", "new" to "новый", "old" to "старый",
        "phone" to "телефон", "device" to "устройство", "app" to "приложение",
        "application" to "приложение", "external" to "внешний", "internal" to "внутренний",
        "only" to "только", "matching" to "подходящий", "completed" to "завершено", "complete" to "завершён",
        "preparing" to "подготовка", "processing" to "обработка", "sound" to "звук", "video" to "видео",
        "background" to "фон", "photo" to "фото", "image" to "изображение", "images" to "изображения",
        "gif" to "GIF", "mouse" to "мышь", "keyboard" to "клавиатура", "controller" to "контроллер",
        "touch" to "сенсорный", "preset" to "профиль", "custom" to "пользовательский",
        "general" to "общие", "and" to "и", "or" to "или", "with" to "с", "without" to "без",
        "from" to "из", "to" to "для", "in" to "в", "on" to "на", "your" to "твой",
        "this" to "этот", "that" to "тот", "the" to "", "a" to "", "an" to "", "of" to "",
        "is" to "", "are" to "", "was" to "", "be" to ""
    )

    private fun translateEnglishFallback(text: String): String {
        val token = Regex("[A-Za-z]+")
        return token.replace(text) { match ->
            val original = match.value
            val translated = EN_RU_WORDS[original.lowercase(Locale.ROOT)] ?: original
            when {
                original.all { it.isUpperCase() } -> translated.uppercase(Locale.ROOT)
                original.firstOrNull()?.isUpperCase() == true && translated.isNotEmpty() ->
                    translated.replaceFirstChar { it.uppercase(Locale.ROOT) }
                else -> translated
            }
        }
    }

}
