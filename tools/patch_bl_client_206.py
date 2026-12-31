#!/usr/bin/env python3
"""NWC Neo build repair: restore the existing BL-Menu contract and fix Kotlin API usage."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "third_party/AmberLauncher/app/src/main/java/com/israadev/nuxlauncher"
MENU = JAVA / "BLClientBMenu.kt"
NAV = JAVA / "ui/screens/BLLauncherChrome.kt"

def add_import(source, package):
    line = "import " + package
    if line not in source:
        first = source.find("\n")
        if first < 0:
            raise SystemExit("Invalid Kotlin source while adding " + line)
        source = source[:first + 1] + "\n" + line + "\n" + source[first + 1:]
    return source

def replace_once(source, old, new, label):
    n = source.count(old)
    if n == 0 and new in source:
        return source
    if n != 1:
        raise SystemExit(f"{label}: expected 1 anchor, found {n}")
    return source.replace(old, new, 1)

if not MENU.is_file() or not NAV.is_file():
    raise SystemExit("NWC menu/navigation source missing")

# 1. Preserve every named argument passed by the established GameActivity call site.
menu = MENU.read_text(encoding="utf-8")
for package in (
    "androidx.compose.runtime.DisposableEffect",
    "androidx.compose.foundation.selection.toggleable",
    "androidx.compose.ui.semantics.Role",
    "androidx.compose.material3.Slider",
    "androidx.compose.material3.Switch",
    "com.israadev.nuxlauncher.core.models.LauncherSettings",
    "com.israadev.nuxlauncher.core.record.ScreenRecorder",
    "com.movtery.inputmap.keycodes.LwjglGlfwKeycode",
    "kotlin.math.roundToInt",
    "androidx.compose.ui.input.key.key",
    "androidx.compose.ui.input.key.type",
):
    menu = add_import(menu, package)

start = menu.find("fun BLClientBMenu(")
end = menu.find(") {", start)
if start < 0 or end < 0:
    raise SystemExit("BLClientBMenu signature missing")
sig = menu[start:end]
sig = sig.replace("stretchMinecraft: Boolean", "stretchEnabled: Boolean")
sig = sig.replace("onStretchMinecraftChange: (Boolean) -> Unit", "onStretchEnabledChange: (Boolean) -> Unit")
params = [
    "showFpsHud: Boolean",
    "onShowFpsHudChange: (Boolean) -> Unit",
    "fpsPinned: Boolean",
    "onFpsPinnedChange: (Boolean) -> Unit",
    "ignoreNotch: Boolean",
    "onIgnoreNotchChange: (Boolean) -> Unit",
    "gyroEnabled: Boolean",
    "onGyroEnabledChange: (Boolean) -> Unit",
    "gyroSensitivity: Int",
    "onGyroSensitivityChange: (Int) -> Unit",
    "resolutionRatio: Int",
    "onResolutionRatioChange: (Int) -> Unit",
    "settings: LauncherSettings",
    "onUpdateSettings: ((LauncherSettings) -> LauncherSettings) -> Unit",
    "onSendKeycode: (Int) -> Unit",
    "gyroSupported: Boolean",
    "gyroSoftware: Boolean",
    "gyroInvertY: Boolean",
    "onGyroInvertYChange: (Boolean) -> Unit",
    "gyroSmoothing: Int",
    "onGyroSmoothingChange: (Int) -> Unit",
]
missing = [p for p in params if p not in sig]
if missing:
    anchor = "    onExitRequest: () -> Unit"
    if anchor not in sig:
        raise SystemExit("BL-Menu onExitRequest parameter missing")
    sig = sig.replace(anchor, anchor + ",\n    " + ",\n    ".join(missing), 1)
menu = menu[:start] + sig + menu[end:]
menu = menu.replace("stretchMinecraft", "stretchEnabled")
menu = menu.replace("onStretchMinecraftChange", "onStretchEnabledChange")

# 2. Scope window constraints before entering nested ColumnScope blocks.
menu = replace_once(
    menu,
    "        ) {\n            val panelHeight = (maxHeight * 0.90f).coerceAtMost(720.dp)\n            val railWidth = if (maxWidth < 640.dp) 136.dp else 184.dp",
    "        ) {\n            val compactLayout = maxWidth < 640.dp\n            val panelHeight = (maxHeight * 0.90f).coerceAtMost(720.dp)\n            val railWidth = if (compactLayout) 136.dp else 184.dp",
    "cache in-game menu width"
)
menu = menu.replace("if (maxWidth < 640.dp)", "if (compactLayout)")

# 3. Restore the sixth tab (the enum is produced by the existing patch161).
enum_start = menu.find("private enum class BMenuPage")
enum_end = menu.find("\n}", enum_start)
if enum_start < 0 or enum_end < 0:
    raise SystemExit("BMenuPage enum missing")
if "FEATURES(" not in menu[enum_start:enum_end]:
    menu = menu[:enum_end] + ',\n    FEATURES("Функции", Icons.Outlined.Settings)' + menu[enum_end:]
menu = replace_once(
    menu,
    "Key.Five -> BMenuPage.SESSION\n                            else -> null",
    "Key.Five -> BMenuPage.SESSION\n                            Key.Six -> BMenuPage.FEATURES\n                            else -> null",
    "add sixth keyboard page"
)
menu = replace_once(
    menu,
    '                    BMenuNavItem(BMenuPage.SESSION, page == BMenuPage.SESSION, "5") { page = BMenuPage.SESSION }',
    '                    BMenuNavItem(BMenuPage.SESSION, page == BMenuPage.SESSION, "5") { page = BMenuPage.SESSION }\n                    BMenuNavItem(BMenuPage.FEATURES, page == BMenuPage.FEATURES, "6") { page = BMenuPage.FEATURES }',
    "add sixth navigation item"
)
menu = menu.replace("1–5  вкладки", "1–6  вкладки").replace("1–5 ВКЛАДКИ", "1–6 ВКЛАДКИ")

# 4. Pause game recording while the menu overlays the game.
if "ScreenRecorder.hold(ScreenRecorder.Hold.MENU)" not in menu:
    menu = replace_once(
        menu,
        "    if (!visible) return",
        """    DisposableEffect(visible) {
        if (visible) ScreenRecorder.hold(ScreenRecorder.Hold.MENU)
        onDispose {
            if (visible) ScreenRecorder.release(ScreenRecorder.Hold.MENU, delayMs = 350L)
        }
    }

    if (!visible) return""",
        "pause recording while BL-Menu is open"
    )

# 5. Restore Minecraft hotkeys under Home.
home_anchor = """                                BMenuAction("Настройки игры", "Параметры текущей сборки", Icons.Outlined.Settings, "OPEN") {
                                    onDismiss(); onOpenGameSettings()
                                }"""
home_replacement = """                                BMenuAction("Настройки игры", "Открыть встроенные игровые параметры", Icons.Outlined.Settings, "SET") {
                                    page = BMenuPage.FEATURES
                                }
                                BMenuSectionTitle("БЫСТРЫЕ КЛАВИШИ MINECRAFT")
                                BMenuAction("ESC · Пауза", "Открыть игровое меню", Icons.Outlined.Keyboard, "ESC") { onDismiss(); onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_ESCAPE) }
                                BMenuAction("T · Чат", "Открыть игровой чат", Icons.Outlined.Keyboard, "T") { onDismiss(); onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_T) }
                                BMenuAction("/ · Команда", "Открыть ввод команды", Icons.Outlined.Keyboard, "/") { onDismiss(); onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_SLASH) }
                                BMenuAction("TAB · Игроки", "Список игроков", Icons.Outlined.Keyboard, "TAB") { onDismiss(); onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_TAB) }
                                BMenuAction("E · Инвентарь", "Открыть инвентарь", Icons.Outlined.Keyboard, "E") { onDismiss(); onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_E) }
                                BMenuAction("F1 · HUD", "Скрыть или показать интерфейс", Icons.Outlined.Keyboard, "F1") { onDismiss(); onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_F1) }
                                BMenuAction("F2 · Скриншот", "Сделать снимок экрана", Icons.Outlined.Keyboard, "F2") { onDismiss(); onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_F2) }
                                BMenuAction("F3 · Отладка", "Показать отладочную информацию", Icons.Outlined.Keyboard, "F3") { onDismiss(); onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_F3) }
                                BMenuAction("F5 · Камера", "Переключить перспективу", Icons.Outlined.Keyboard, "F5") { onDismiss(); onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_F5) }"""
menu = replace_once(menu, home_anchor, home_replacement, "restore Minecraft quick keys")

# 6. Restore complete Controls settings using the new NWC Neo cards.
cs = menu.find("                            BMenuPage.CONTROLS -> {")
ce = menu.find("                            BMenuPage.DISPLAY -> {", cs)
if cs < 0 or ce < 0:
    raise SystemExit("Controls page block missing")
controls = r'''                            BMenuPage.CONTROLS -> {
                                BMenuSectionTitle("ВВОД И УПРАВЛЕНИЕ")
                                BMenuAction("Открыть клавиатуру", "Показать экранную клавиатуру Android", Icons.Outlined.Keyboard, "KEY") { onDismiss(); onRequestKeyboard() }
                                BMenuAction(if (controlsVisible) "Скрыть сенсорные кнопки" else "Показать сенсорные кнопки",
                                    "Показать или скрыть экранное управление", Icons.Outlined.Tune,
                                    if (controlsVisible) "ON" else "OFF", active = controlsVisible) {
                                    onDismiss(); onToggleControls()
                                }
                                BMenuAction("Редактор раскладки", "Размер и положение кнопок Minecraft", Icons.Outlined.Settings, "EDIT") { onDismiss(); onOpenCustomGui() }
                                BMenuSectionTitle("ЧУВСТВИТЕЛЬНОСТЬ И КУРСОР")
                                BMenuSettingSlider("Чувствительность курсора", "Скорость виртуального курсора", settings.cursorSensitivity, 50..300) { value ->
                                    onUpdateSettings { it.copy(cursorSensitivity = value) }
                                }
                                BMenuSettingSlider("Чувствительность камеры", "Скорость поворота камеры", settings.captureSensitivity, 50..300) { value ->
                                    onUpdateSettings { it.copy(captureSensitivity = value) }
                                }
                                BMenuSettingSlider("Размер курсора", "Размер указателя в игровом меню", settings.mouseSizeDp, 16..48) { value ->
                                    onUpdateSettings { it.copy(mouseSizeDp = value) }
                                }
                                BMenuSettingToggle("Режим прямого касания", "Нажатие вместо управления как трекпадом", settings.mouseControlMode == "CLICK") { enabled ->
                                    onUpdateSettings { it.copy(mouseControlMode = if (enabled) "CLICK" else "SLIDE") }
                                }
                                BMenuSettingToggle("Поворот камеры от кнопок", "Перемещение пальца по кнопке поворачивает камеру", settings.buttonLookDrag) { enabled ->
                                    onUpdateSettings { it.copy(buttonLookDrag = enabled) }
                                }
                                BMenuSettingToggle("Переход между кнопками", "Перемещать палец между кнопками без отрыва", settings.buttonSlide) { enabled ->
                                    onUpdateSettings { it.copy(buttonSlide = enabled) }
                                }
                                BMenuSettingSlider("Прозрачность управления", "Прозрачность экранных кнопок", settings.controlOpacityPercent, 30..100) { value ->
                                    onUpdateSettings { it.copy(controlOpacityPercent = value) }
                                }
                                BMenuSettingToggle("Атака касанием", "Атаковать касанием свободной области экрана", settings.touchAttackEnabled) { enabled ->
                                    onUpdateSettings { it.copy(touchAttackEnabled = enabled) }
                                }
                                BMenuSettingToggle("Выбор ячейки касанием", "Выбирать слот панели быстрого доступа", settings.hotbarTouchEnabled) { enabled ->
                                    onUpdateSettings { it.copy(hotbarTouchEnabled = enabled) }
                                }
                                BMenuSettingToggle("Предпросмотр ввода", "Показывать набираемый текст над клавиатурой", settings.typingPreview) { enabled ->
                                    onUpdateSettings { it.copy(typingPreview = enabled) }
                                }
                                BMenuSectionTitle("ФИЗИЧЕСКАЯ МЫШЬ")
                                BMenuSettingToggle("Системный указатель", "Использовать системный курсор Android", settings.physicalMouseSystemPointer) { enabled ->
                                    onUpdateSettings { it.copy(physicalMouseSystemPointer = enabled) }
                                }
                                BMenuSettingSlider("Скорость курсора мыши", "Скорость перемещения курсора", settings.physicalMouseCursorSpeed, 20..300) { value ->
                                    onUpdateSettings { it.copy(physicalMouseCursorSpeed = value) }
                                }
                                BMenuSettingSlider("Скорость камеры мышью", "Скорость поворота камеры физической мышью", settings.physicalMouseCameraSpeed, 20..300) { value ->
                                    onUpdateSettings { it.copy(physicalMouseCameraSpeed = value) }
                                }
                            }

'''
menu = menu[:cs] + controls + menu[ce:]

# 7. Restore render-scale, stretch and notch controls.
ds = menu.find("                            BMenuPage.DISPLAY -> {")
de = menu.find("                            BMenuPage.RECORD -> {", ds)
if ds < 0 or de < 0:
    raise SystemExit("Display page block missing")
display = r'''                            BMenuPage.DISPLAY -> {
                                BMenuSectionTitle("ЭКРАН И МАСШТАБ")
                                BMenuAction(if (stretchEnabled) "Отключить растяжение" else "Включить растяжение",
                                    "Режим масштабирования игрового изображения", Icons.Outlined.Tune,
                                    if (stretchEnabled) "ON" else "OFF", active = stretchEnabled) {
                                    onStretchEnabledChange(!stretchEnabled)
                                }
                                BMenuSettingSlider("Разрешение рендера", "Масштаб игрового изображения · 40–125%",
                                    resolutionRatio.coerceIn(40, 125), 40..125, enabled = !settings.customResolution) { value ->
                                    onResolutionRatioChange(value)
                                }
                                BMenuSettingToggle("Игнорировать вырез экрана",
                                    "Разрешить игре занимать область под камерой и вырезом", ignoreNotch) {
                                    onIgnoreNotchChange(it)
                                }
                                if (settings.customResolution) {
                                    BMenuHint("Включено пользовательское разрешение. Ползунок масштаба временно недоступен.")
                                }
                                BMenuHint("Изменения масштаба применяются к игровому буферу, не растягивая системные панели Android.")
                            }

'''
menu = menu[:ds] + display + menu[de:]

# 8. Restore all recording controls.
rs = menu.find("                            BMenuPage.RECORD -> {")
re_ = menu.find("                            BMenuPage.SESSION -> {", rs)
if rs < 0 or re_ < 0:
    raise SystemExit("Record page block missing")
record = r'''                            BMenuPage.RECORD -> {
                                BMenuSectionTitle("ЗАПИСЬ ЭКРАНА")
                                BMenuAction(
                                    if (ScreenRecorder.isRecording) "Остановить запись" else "Начать запись",
                                    if (ScreenRecorder.isRecording) "Запись экрана сейчас активна" else "Записать игровой экран Minecraft",
                                    Icons.Outlined.Videocam, if (ScreenRecorder.isRecording) "STOP" else "REC"
                                ) { onDismiss(); onToggleRecord() }
                                BMenuSectionTitle("ПАРАМЕТРЫ ЗАПИСИ")
                                BMenuSettingToggle("Записывать сенсорные кнопки", "Включать экранные элементы управления в видео", settings.recordWithControls) { enabled ->
                                    onUpdateSettings { it.copy(recordWithControls = enabled) }
                                }
                                BMenuSettingToggle("Записывать микрофон", "Добавлять звук микрофона в запись", settings.recordMic) { enabled ->
                                    onUpdateSettings { it.copy(recordMic = enabled) }
                                }
                                BMenuSettingToggle("Защита от перегрева", "Автоматически ограничивать нагрузку при перегреве во время записи", settings.recordThermalGuard) { enabled ->
                                    onUpdateSettings { it.copy(recordThermalGuard = enabled) }
                                }
                                BMenuAction(
                                    title = "Качество: " + when (settings.recordQuality) {
                                        "eco" -> "Экономное · 540p"
                                        "high" -> "Высокое · 1080p"
                                        else -> "Обычное · 720p"
                                    },
                                    subtitle = "Нажми, чтобы переключить качество записи",
                                    icon = Icons.Outlined.Videocam, keyHint = "QUALITY",
                                    onClick = {
                                        val next = when (settings.recordQuality) {
                                            "eco" -> "light"
                                            "light" -> "high"
                                            else -> "eco"
                                        }
                                        onUpdateSettings { it.copy(recordQuality = next) }
                                    }
                                )
                                BMenuAction(
                                    title = "Частота записи: " + settings.recordFps + " кадров/с",
                                    subtitle = "Переключить 30/60 кадров в секунду",
                                    icon = Icons.Outlined.Videocam, keyHint = "FPS",
                                    onClick = { onUpdateSettings { it.copy(recordFps = if (it.recordFps == 60) 30 else 60) } }
                                )
                            }

'''
menu = menu[:rs] + record + menu[re_:]

# 9. Restore FPS and full gyro parameters inside the sixth Features page.
if "BMenuPage.FEATURES -> {" not in menu:
    marker = "                            BMenuPage.HOME -> {"
    features = r'''                            BMenuPage.FEATURES -> {
                                BMenuSectionTitle("ОСНОВНЫЕ НАСТРОЙКИ MINECRAFT")
                                BMenuSettingToggle("FPS и RAM HUD", "Показывать счётчик производительности поверх игры", showFpsHud) {
                                    onShowFpsHudChange(it)
                                }
                                BMenuSettingToggle("Закрепить FPS", "Оставлять счётчик видимым при скрытии кнопок", fpsPinned) {
                                    onFpsPinnedChange(it)
                                }
                                BMenuSettingToggle("Гироскоп", "Поворачивать камеру движением телефона", gyroEnabled) {
                                    onGyroEnabledChange(it)
                                }
                                BMenuSettingSlider("Чувствительность гироскопа", "Точность поворота камеры · 25–400%",
                                    gyroSensitivity.coerceIn(25, 400), 25..400) { value ->
                                    onGyroSensitivityChange(value)
                                }
                                BMenuSectionTitle("ДАТЧИК И КАЛИБРОВКА")
                                BMenuHint(if (gyroSupported) {
                                    if (gyroSoftware) "Используется программная оценка движения устройства."
                                    else "Обнаружен физический гироскоп устройства."
                                } else {
                                    "Датчик гироскопа не обнаружен; аппаратный режим недоступен."
                                })
                                BMenuSettingToggle("Инвертировать ось Y", "Изменить вертикальное направление камеры", gyroInvertY) {
                                    onGyroInvertYChange(it)
                                }
                                BMenuSettingSlider("Сглаживание гироскопа", "Уменьшает дрожание камеры · 0–100%",
                                    gyroSmoothing.coerceIn(0, 100), 0..100) { value ->
                                    onGyroSmoothingChange(value)
                                }
                            }

'''
    menu = replace_once(menu, marker, features + marker, "restore full FPS and gyro controls")
else:
    raise SystemExit("FEATURES branch unexpectedly exists; refusing to duplicate it.")

# 10. Add Neo-native, focusable controls with one callback per row.
if "private fun BMenuSettingToggle(" not in menu:
    helpers = r'''@Composable
private fun BMenuSettingToggle(
    title: String,
    subtitle: String,
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit
) {
    val shape = RoundedCornerShape(14.dp)
    Row(
        Modifier.fillMaxWidth().clip(shape)
            .background(NWCMenuPanel)
            .border(1.dp, NWCMenuBorder, shape)
            .toggleable(value = checked, role = Role.Switch, onValueChange = onCheckedChange)
            .focusable()
            .padding(start = 12.dp, end = 7.dp, top = 9.dp, bottom = 9.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Column(Modifier.weight(1f).padding(end = 9.dp), verticalArrangement = Arrangement.spacedBy(3.dp)) {
            Text(title, color = NWCMenuText, fontSize = 10.5.sp, fontWeight = FontWeight.SemiBold)
            Text(subtitle, color = NWCMenuMuted, fontSize = 8.5.sp, lineHeight = 12.sp)
        }
        Switch(checked = checked, onCheckedChange = null)
    }
}

@Composable
private fun BMenuSettingSlider(
    title: String,
    subtitle: String,
    value: Int,
    range: IntRange,
    enabled: Boolean = true,
    onValueChange: (Int) -> Unit
) {
    val shape = RoundedCornerShape(14.dp)
    Column(
        Modifier.fillMaxWidth().clip(shape)
            .background(NWCMenuPanel)
            .border(1.dp, NWCMenuBorder, shape)
            .padding(horizontal = 12.dp, vertical = 9.dp),
        verticalArrangement = Arrangement.spacedBy(3.dp)
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text(title, color = NWCMenuText, fontSize = 10.5.sp, fontWeight = FontWeight.SemiBold)
                Text(subtitle, color = NWCMenuMuted, fontSize = 8.5.sp, lineHeight = 12.sp)
            }
            Text(
                if (title == "Размер курсора") "$value dp" else "$value%",
                color = NWCMenuAccent,
                fontSize = 10.sp,
                fontWeight = FontWeight.Bold
            )
        }
        Slider(
            value = value.coerceIn(range.first, range.last).toFloat(),
            onValueChange = { onValueChange(it.roundToInt()) },
            valueRange = range.first.toFloat()..range.last.toFloat(),
            enabled = enabled
        )
    }
}

'''
    menu = replace_once(menu, "@Composable\nprivate fun BMenuSectionTitle(title: String)", helpers + "@Composable\nprivate fun BMenuSectionTitle(title: String)", "add in-game slider and switch rows")

MENU.write_text(menu, encoding="utf-8")

# 11. Fix launcher navigation's required homeStyle argument and Compose key event imports.
nav = NAV.read_text(encoding="utf-8")
for package in (
    "androidx.compose.ui.input.key.key",
    "androidx.compose.ui.input.key.type",
):
    nav = add_import(nav, package)
if "val homeStyle = currentTab == \"home\"" not in nav:
    nav = replace_once(
        nav,
        ") {\n    var expanded by rememberSaveable { mutableStateOf(false) }",
        ") {\n    val homeStyle = currentTab == \"home\"\n    var expanded by rememberSaveable { mutableStateOf(false) }",
        "cache Home navigation mode"
    )
nav = replace_once(
    nav,
    "                                delayMillis = index * 12,",
    "                                homeStyle = homeStyle,\n                                delayMillis = index * 12,",
    "pass required homeStyle to row"
)
NAV.write_text(nav, encoding="utf-8")

# 12. Static checks.
menu = MENU.read_text(encoding="utf-8")
nav = NAV.read_text(encoding="utf-8")
for token in (
    "stretchEnabled: Boolean",
    "onStretchEnabledChange: (Boolean) -> Unit",
    "showFpsHud: Boolean",
    "fpsPinned: Boolean",
    "ignoreNotch: Boolean",
    "gyroEnabled: Boolean",
    "resolutionRatio: Int",
    "settings: LauncherSettings",
    "onUpdateSettings:",
    "onSendKeycode: (Int) -> Unit",
    "gyroSupported: Boolean",
    "gyroInvertY: Boolean",
    "gyroSmoothing: Int",
    "BMenuPage.FEATURES -> {",
    "Key.Six -> BMenuPage.FEATURES",
    "settings.cursorSensitivity",
    "settings.physicalMouseCameraSpeed",
    "settings.recordMic",
    "settings.recordThermalGuard",
    "ScreenRecorder.hold(ScreenRecorder.Hold.MENU)",
    "onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_ESCAPE)",
):
    if token not in menu:
        raise SystemExit("Missing NWC BL-Menu contract: " + token)
if "homeStyle = homeStyle" not in nav:
    raise SystemExit("Missing homeStyle argument in BLQuickNavRow call.")
for source, label in ((menu, "BL-Menu"), (nav, "launcher chrome")):
    if "import androidx.compose.ui.input.key.key" not in source or "import androidx.compose.ui.input.key.type" not in source:
        raise SystemExit("Missing Compose KeyEvent extension imports in " + label)
print("NWC Neo repair applied: complete BL-Menu API, gameplay options, six tabs, input controls, key handling, and homeStyle signature.")
