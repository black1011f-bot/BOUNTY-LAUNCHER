#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0 integration: user media, old BL-Menu controls, glass HUD and scrolling."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
VERSION_FILE = ROOT / "BL_CLIENT_VERSION"

def replace_once(path: Path, old: str, new: str, label: str) -> str:
    if not path.is_file():
        raise SystemExit(f"{label}: missing {path}")
    source = path.read_text(encoding="utf-8")
    n = source.count(old)
    if n == 0 and new in source:
        return source
    if n != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {n} in {path}")
    source = source.replace(old, new, 1)
    path.write_text(source, encoding="utf-8")
    return source

def add_import(source: str, package: str) -> str:
    line = "import " + package
    if line in source:
        return source
    pos = source.find("\n")
    if pos < 0:
        raise SystemExit("Cannot add import " + line)
    return source[:pos + 1] + "\n" + line + "\n" + source[pos + 1:]

def insert_before_page_close(source: str, page: str, next_page: str, body: str) -> str:
    a = source.find(f"BMenuPage.{page} -> {{")
    if a < 0:
        raise SystemExit(f"BL-Menu page {page} is missing")
    b = source.find(f"BMenuPage.{next_page} -> {{", a + 1)
    if b < 0:
        raise SystemExit(f"BL-Menu next page {next_page} is missing")
    close = source.rfind("\n                        }", a, b)
    if close < 0:
        raise SystemExit(f"Cannot locate end of BL-Menu page {page}")
    if body.strip() in source[a:close]:
        return source
    return source[:close] + "\n" + body.rstrip() + source[close:]

# 1. Version identity: the existing 1.1.0 patch chain runs first; this is the final 1.2.0 step.
if not VERSION_FILE.is_file() or VERSION_FILE.read_text(encoding="utf-8").strip() != "1.1.0":
    raise SystemExit("Expected BL_CLIENT_VERSION 1.1.0 before applying the 1.2.0 integration.")
gradle = APP / "build.gradle.kts"
g = gradle.read_text(encoding="utf-8")
g, count = re.subn(r"(?m)^(\s*versionCode\s*=\s*)1001000\s*$", r"\g<1>1002000", g, count=1)
if count == 0 and "versionCode = 1002000" not in g:
    raise SystemExit("Android versionCode 1.1.0 -> 1.2.0 anchor is missing.")
g = g.replace('?: "1.1.0"', '?: "1.2.0"')
if '?: "1.2.0"' not in g:
    raise SystemExit("Android versionName 1.2.0 could not be set.")
if 'applicationIdSuffix = ".featuretest"' not in g:
    raise SystemExit("Refusing to alter the isolated TEST package into the stable package.")
gradle.write_text(g, encoding="utf-8")
VERSION_FILE.write_text("1.2.0\n", encoding="utf-8")

# 2. Keep the exact bundled source audio and infinite loop. HomeVideoPlayer already uses
# MediaPlayer.isLooping and fitCover(); remove its automatic mute-on-other-music behavior.
player = JAVA / "ui/components/HomeVideoPlayer.kt"
if not player.is_file():
    raise SystemExit("HomeVideoPlayer.kt is missing; cannot guarantee the bundled music loop.")
p = player.read_text(encoding="utf-8")
old_mute = "volume = if (vol > 0f && play && !wasPlaying && otherMusicActive()) 0f else vol"
if old_mute in p:
    p = p.replace(old_mute, "volume = vol.coerceIn(0f, 1f)", 1)
elif "volume = vol.coerceIn(0f, 1f)" not in p:
    raise SystemExit("Could not remove the automatic background-audio mute.")
if "mp.isLooping = true" not in p or "private fun fitCover()" not in p:
    raise SystemExit("The background player must keep its infinite loop and aspect-preserving adaptive crop.")
player.write_text(p, encoding="utf-8")

dashboard = JAVA / "ui/screens/DashboardScreen.kt"
d = dashboard.read_text(encoding="utf-8")
d, n = re.subn(r"(?m)^(\s*val videoVolume = )0f\s*$", r"\g<1>1f", d, count=1)
if n == 0 and "val videoVolume = 1f" not in d:
    raise SystemExit("The 1.1.0 muted DashboardScreen videoVolume anchor is missing.")
d = d.replace("installed_1_1_0", "installed_1_2_0")
dashboard.write_text(d, encoding="utf-8")

for path in (
    JAVA / "ui/components/GameLoadingOverlay.kt",
    JAVA / "BLClientBMenu.kt",
):
    if not path.is_file():
        raise SystemExit(f"Missing video layer owner: {path}")
    s = path.read_text(encoding="utf-8")
    if "volume = 0f," in s:
        s = s.replace("volume = 0f,", "volume = 1f,")
    if "sharedVideoFile" in s and "volume = 0f," in s:
        raise SystemExit(f"The bundled audio is still muted in {path}")
    path.write_text(s, encoding="utf-8")

# 3. Old BL-Menu features from 1.0.53 are wired into the new menu with real persisted settings.
menu = JAVA / "BLClientBMenu.kt"
game = JAVA / "GameActivity.kt"
if not menu.is_file() or not game.is_file():
    raise SystemExit("Modern BL-Menu or GameActivity source is missing.")
b = menu.read_text(encoding="utf-8")
for imp in (
    "androidx.compose.runtime.DisposableEffect",
    "androidx.compose.material3.Slider",
    "androidx.compose.material3.Switch",
    "com.israadev.nuxlauncher.core.models.LauncherSettings",
    "com.israadev.nuxlauncher.core.record.ScreenRecorder",
    "com.movtery.inputmap.keycodes.LwjglGlfwKeycode",
    "kotlin.math.roundToInt",
):
    b = add_import(b, imp)

sig_start = b.find("fun BLClientBMenu(")
sig_end = b.find(") {", sig_start)
if sig_start < 0 or sig_end < 0:
    raise SystemExit("Cannot locate modern BL-Menu signature.")
signature = b[sig_start:sig_end]
extra_signature = """    settings: LauncherSettings,
    onUpdateSettings: ((LauncherSettings) -> LauncherSettings) -> Unit,
    onSendKeycode: (Int) -> Unit,
    gyroSupported: Boolean,
    gyroSoftware: Boolean,
    gyroInvertY: Boolean,
    onGyroInvertYChange: (Boolean) -> Unit,
    gyroSmoothing: Int,
    onGyroSmoothingChange: (Int) -> Unit"""
if "settings: LauncherSettings" not in signature:
    b = b[:sig_end].rstrip()
    if not b.endswith(","):
        b += ","
    b += "\n" + extra_signature + "\n" + b[sig_end:]

# Pause capture while the menu is open, as in the old 1.0.53 GameMenuSheet.
if "ScreenRecorder.hold(ScreenRecorder.Hold.MENU)" not in b:
    anchor = "    var page by remember { mutableStateOf(BMenuPage.HOME) }"
    replacement = anchor + """
    DisposableEffect(visible) {
        if (visible) ScreenRecorder.hold(ScreenRecorder.Hold.MENU)
        onDispose {
            if (visible) ScreenRecorder.release(ScreenRecorder.Hold.MENU, delayMs = 350L)
        }
    }"""
    if anchor not in b:
        raise SystemExit("Cannot preserve the old BL-Menu recording pause behavior.")
    b = b.replace(anchor, replacement, 1)

# HOME: restore all old quick keyboard shortcuts as direct game key events.
home_anchor = '                            BMenuHint("Назначенная клавиша сохраняется между запусками.")'
home_shortcuts = """
                            BMenuSectionTitle("Быстрые клавиши Minecraft")
                            BMenuAction("ESC · Пауза", "Открыть игровое меню", Icons.Outlined.Keyboard,
                                onClick = { onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_ESCAPE) })
                            BMenuAction("T · Чат", "Открыть игровой чат", Icons.Outlined.Keyboard,
                                onClick = { onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_T) })
                            BMenuAction("/ · Команда", "Открыть поле ввода команды", Icons.Outlined.Keyboard,
                                onClick = { onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_SLASH) })
                            BMenuAction("TAB · Игроки", "Показать список игроков", Icons.Outlined.Keyboard,
                                onClick = { onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_TAB) })
                            BMenuAction("E · Инвентарь", "Открыть инвентарь", Icons.Outlined.Keyboard,
                                onClick = { onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_E) })
                            BMenuAction("F1 · Скрыть HUD", "Переключить интерфейс Minecraft", Icons.Outlined.Keyboard,
                                onClick = { onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_F1) })
                            BMenuAction("F2 · Скриншот", "Сделать снимок экрана", Icons.Outlined.Keyboard,
                                onClick = { onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_F2) })
                            BMenuAction("F3 · Отладка", "Открыть отладочную информацию", Icons.Outlined.Keyboard,
                                onClick = { onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_F3) })
                            BMenuAction("F5 · Камера", "Переключить перспективу", Icons.Outlined.Keyboard,
                                onClick = { onSendKeycode(LwjglGlfwKeycode.GLFW_KEY_F5) })
"""
if home_anchor in b and "Быстрые клавиши Minecraft" not in b:
    b = b.replace(home_anchor, home_shortcuts + "\n" + home_anchor, 1)

# CONTROLS: restore the old mouse/touch settings with sliders and persisted toggles.
controls_body = """
                            BMenuSectionTitle("Чувствительность и курсор")
                            BMenuSettingSlider("Чувствительность курсора", "Скорость виртуального курсора",
                                settings.cursorSensitivity, 50..300) {
                                onUpdateSettings { it.copy(cursorSensitivity = it_value) }
                            }
                            BMenuSettingSlider("Чувствительность камеры", "Скорость поворота камеры",
                                settings.captureSensitivity, 50..300) {
                                onUpdateSettings { it.copy(captureSensitivity = it_value) }
                            }
                            BMenuSettingSlider("Размер курсора", "Размер указателя в игровом меню",
                                settings.mouseSizeDp, 16..48) {
                                onUpdateSettings { it.copy(mouseSizeDp = it_value) }
                            }
                            BMenuSettingToggle("Режим прямого касания", "Включает прямое нажатие вместо управления как трекпадом",
                                settings.mouseControlMode == "CLICK") { enabled ->
                                onUpdateSettings { it.copy(mouseControlMode = if (enabled) "CLICK" else "SLIDE") }
                            }
                            BMenuSettingToggle("Поворот камеры от кнопок", "Перемещение пальца с кнопки может поворачивать камеру",
                                settings.buttonLookDrag) { enabled ->
                                onUpdateSettings { it.copy(buttonLookDrag = enabled) }
                            }
                            BMenuSettingToggle("Переход между кнопками", "Переход пальцем между сенсорными кнопками без отрыва",
                                settings.buttonSlide) { enabled ->
                                onUpdateSettings { it.copy(buttonSlide = enabled) }
                            }
                            BMenuSettingSlider("Прозрачность управления", "Прозрачность игровых сенсорных кнопок",
                                settings.controlOpacityPercent, 30..100) {
                                onUpdateSettings { it.copy(controlOpacityPercent = it_value) }
                            }
                            BMenuSettingToggle("Атака касанием", "Атака при касании свободной области игрового экрана",
                                settings.touchAttackEnabled) { enabled ->
                                onUpdateSettings { it.copy(touchAttackEnabled = enabled) }
                            }
                            BMenuSettingToggle("Выбор ячейки касанием", "Выбирать слот панели быстрого доступа касанием",
                                settings.hotbarTouchEnabled) { enabled ->
                                onUpdateSettings { it.copy(hotbarTouchEnabled = enabled) }
                            }
                            BMenuSettingToggle("Предпросмотр ввода", "Показывать набираемый текст над клавиатурой",
                                settings.typingPreview) { enabled ->
                                onUpdateSettings { it.copy(typingPreview = enabled) }
                            }
                            BMenuSectionTitle("Физическая мышь")
                            BMenuSettingToggle("Системный указатель", "Использовать системный курсор Android",
                                settings.physicalMouseSystemPointer) { enabled ->
                                onUpdateSettings { it.copy(physicalMouseSystemPointer = enabled) }
                            }
                            BMenuSettingSlider("Скорость курсора мыши", "Скорость перемещения курсора",
                                settings.physicalMouseCursorSpeed, 20..300) {
                                onUpdateSettings { it.copy(physicalMouseCursorSpeed = it_value) }
                            }
                            BMenuSettingSlider("Скорость камеры мышью", "Скорость поворота камеры физической мышью",
                                settings.physicalMouseCameraSpeed, 20..300) {
                                onUpdateSettings { it.copy(physicalMouseCameraSpeed = it_value) }
                            }
"""
# Each slider lambda uses a local parameter named it_value; convert it into explicit lambda syntax.
controls_body = controls_body.replace(") {\n                                onUpdateSettings { it.copy(cursorSensitivity = it_value) }", ") { newValue ->\n                                onUpdateSettings { it.copy(cursorSensitivity = newValue) }")
controls_body = controls_body.replace(") {\n                                onUpdateSettings { it.copy(captureSensitivity = it_value) }", ") { newValue ->\n                                onUpdateSettings { it.copy(captureSensitivity = newValue) }")
controls_body = controls_body.replace(") {\n                                onUpdateSettings { it.copy(mouseSizeDp = it_value) }", ") { newValue ->\n                                onUpdateSettings { it.copy(mouseSizeDp = newValue) }")
controls_body = controls_body.replace(") {\n                                onUpdateSettings { it.copy(controlOpacityPercent = it_value) }", ") { newValue ->\n                                onUpdateSettings { it.copy(controlOpacityPercent = newValue) }")
controls_body = controls_body.replace(") {\n                                onUpdateSettings { it.copy(physicalMouseCursorSpeed = it_value) }", ") { newValue ->\n                                onUpdateSettings { it.copy(physicalMouseCursorSpeed = newValue) }")
controls_body = controls_body.replace(") {\n                                onUpdateSettings { it.copy(physicalMouseCameraSpeed = it_value) }", ") { newValue ->\n                                onUpdateSettings { it.copy(physicalMouseCameraSpeed = newValue) }")

b = insert_before_page_close(b, "CONTROLS", "DISPLAY", controls_body)

# DISPLAY: preserve screen scale, stretch, FPS readout, pinned counter and display cutout control.
display_body = """
                            BMenuSectionTitle("Счётчик и область экрана")
                            BMenuSettingToggle("Показывать FPS и ОЗУ", "Счётчик производительности поверх игры",
                                showFpsHud) { onShowFpsHudChange(it) }
                            BMenuSettingToggle("Закрепить счётчик", "Оставлять FPS видимым при скрытии сенсорных кнопок",
                                fpsPinned) { onFpsPinnedChange(it) }
                            BMenuSettingToggle("Игнорировать вырез экрана", "Разрешить игре занимать область под вырезом",
                                ignoreNotch) { onIgnoreNotchChange(it) }
                            BMenuSettingSlider("Масштаб рендеринга", "Масштаб изображения Minecraft",
                                resolutionRatio, 40..125) { newValue ->
                                onResolutionRatioChange(newValue)
                            }
                            if (settings.customResolution) {
                                BMenuHint("Используется пользовательское разрешение Minecraft. Обычный масштаб рендеринга может не применяться.")
                            }
"""
b = insert_before_page_close(b, "DISPLAY", "RECORD", display_body)

# FEATURES: restore all gyro modes/parameters rather than only a coarse on/off control.
features_body = """
                            BMenuSectionTitle("Гироскоп")
                            BMenuHint(if (gyroSupported) {
                                if (gyroSoftware) "Используется программная оценка движения устройства." else "Обнаружен физический гироскоп устройства."
                            } else {
                                "Датчик гироскопа не обнаружен; аппаратный режим недоступен."
                            })
                            BMenuSettingToggle("Инвертировать ось Y", "Изменить направление вертикального движения камеры",
                                gyroInvertY) { onGyroInvertYChange(it) }
                            BMenuSettingSlider("Сглаживание гироскопа", "Уменьшает дрожание камеры",
                                gyroSmoothing.coerceIn(0, 100), 0..100) { newValue ->
                                onGyroSmoothingChange(newValue)
                            }
"""
b = insert_before_page_close(b, "FEATURES", "CONTROLS", features_body)

# RECORD: keep the original capture-with-controls option and the old quality / frame-rate presets.
record_body = """
                            BMenuSectionTitle("Параметры записи")
                            BMenuSettingToggle("Записывать сенсорные кнопки", "Включать экранные элементы управления в видео",
                                settings.recordWithControls) { enabled ->
                                onUpdateSettings { it.copy(recordWithControls = enabled) }
                            }
                            BMenuAction(
                                title = "Качество: " + when (settings.recordQuality) {
                                    "eco" -> "Экономное · 540p"
                                    "high" -> "Высокое · 1080p"
                                    else -> "Обычное · 720p"
                                },
                                subtitle = "Нажми, чтобы переключить качество записи",
                                icon = Icons.Outlined.Videocam,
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
                                subtitle = "Переключение между 30 и 60 кадрами/с",
                                icon = Icons.Outlined.Videocam,
                                onClick = {
                                    onUpdateSettings { it.copy(recordFps = if (it.recordFps == 60) 30 else 60) }
                                }
                            )
"""
b = insert_before_page_close(b, "RECORD", "SESSION", record_body)

# Add reusable native settings controls to the modern glass panel.
helper_anchor = "@Composable\nprivate fun BMenuSectionTitle(title: String)"
helpers = """@Composable
private fun BMenuSettingToggle(
    title: String,
    subtitle: String,
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit
) {
    val shape = RoundedCornerShape(13.dp)
    Row(
        modifier = Modifier.fillMaxWidth().clip(shape)
            .background(BMenuCard)
            .border(1.dp, Color.White.copy(alpha = 0.18f), shape)
            .padding(start = 11.dp, end = 7.dp, top = 7.dp, bottom = 7.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Column(Modifier.weight(1f).padding(end = 7.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(title, color = BMenuText, fontSize = 11.sp, fontWeight = FontWeight.SemiBold)
            Text(subtitle, color = BMenuMuted, fontSize = 9.sp, lineHeight = 12.sp)
        }
        Switch(checked = checked, onCheckedChange = onCheckedChange)
    }
}

@Composable
private fun BMenuSettingSlider(
    title: String,
    subtitle: String,
    value: Int,
    range: IntRange,
    onValueChange: (Int) -> Unit
) {
    val shape = RoundedCornerShape(13.dp)
    Column(
        modifier = Modifier.fillMaxWidth().clip(shape)
            .background(BMenuCard)
            .border(1.dp, Color.White.copy(alpha = 0.18f), shape)
            .padding(horizontal = 11.dp, vertical = 8.dp),
        verticalArrangement = Arrangement.spacedBy(3.dp)
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text(title, color = BMenuText, fontSize = 11.sp, fontWeight = FontWeight.SemiBold)
                Text(subtitle, color = BMenuMuted, fontSize = 9.sp, lineHeight = 12.sp)
            }
            Text("$value%", color = BMenuText, fontSize = 10.sp, fontWeight = FontWeight.Bold)
        }
        Slider(
            value = value.coerceIn(range.first, range.last).toFloat(),
            onValueChange = { onValueChange(it.roundToInt()) },
            valueRange = range.first.toFloat()..range.last.toFloat()
        )
    }
}

"""
if helpers.strip() not in b:
    if helper_anchor not in b:
        raise SystemExit("Could not add the modern BL-Menu settings controls.")
    b = b.replace(helper_anchor, helpers + helper_anchor, 1)
menu.write_text(b, encoding="utf-8")

# Wire the real 1.0.53 settings state/callbacks into the modern BL-Menu call site.
g = game.read_text(encoding="utf-8")
anchor = '            onResolutionRatioChange = { ratio -> SettingsManager.updateSettings(context, launcherSettings.copy(resolutionRatio = ratio)) }'
new_args = anchor + """,
            settings = launcherSettings,
            onUpdateSettings = { change ->
                SettingsManager.updateSettings(context, change(SettingsManager.settings.value))
            },
            onSendKeycode = { keycode ->
                CallbackBridge.sendKeyPress(keycode, true)
                CallbackBridge.sendKeyPress(keycode, false)
            },
            gyroSupported = gyroLook.supported,
            gyroSoftware = gyroLook.isSoftware,
            gyroInvertY = launcherSettings.gyroInvertY,
            onGyroInvertYChange = { enabled ->
                SettingsManager.updateSettings(context, launcherSettings.copy(gyroInvertY = enabled))
            },
            gyroSmoothing = GyroLook.effectiveSmoothing(launcherSettings.gyroSmoothing, gyroLook.kind),
            onGyroSmoothingChange = { value ->
                SettingsManager.updateSettings(context, launcherSettings.copy(gyroSmoothing = value))
            }"""
if anchor not in g:
    if "settings = launcherSettings" not in g:
        raise SystemExit("Cannot locate the modern BL-Menu GameActivity call site.")
else:
    g = g.replace(anchor, new_args, 1)
game.write_text(g, encoding="utf-8")

# 4. Versions: move the header, selected card, filters and list into one scrollable column.
versions = JAVA / "ui/screens/BLVersionsScreen.kt"
if not versions.is_file():
    raise SystemExit("BLVersionsScreen.kt is missing.")
v = versions.read_text(encoding="utf-8")
for imp in (
    "androidx.compose.animation.AnimatedVisibility",
    "androidx.compose.animation.fadeIn",
    "androidx.compose.animation.fadeOut",
    "androidx.compose.animation.slideInVertically",
    "androidx.compose.animation.core.tween",
):
    v = add_import(v, imp)
outer = """        Column(
            modifier = Modifier.fillMaxSize()
                .padding(start = 15.dp, end = 15.dp, top = 13.dp, bottom = 8.dp),
            verticalArrangement = Arrangement.spacedBy(9.dp)
        ) {"""
outer_new = """        Column(
            modifier = Modifier.fillMaxSize()
                .verticalScroll(rememberScrollState())
                .padding(start = 15.dp, end = 15.dp, top = 13.dp, bottom = 8.dp),
            verticalArrangement = Arrangement.spacedBy(9.dp)
        ) {"""
v = replace_once(versions, outer, outer_new, "make the complete versions section scroll as one page")
old_list = """                else -> LazyColumn(
                    modifier = Modifier.weight(1f).fillMaxWidth(),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                    contentPadding = PaddingValues(bottom = 14.dp)
                ) {
                    items(filtered, key = { it.id }) { instance ->
                        BLVVersionCard(
                            instance = instance,
                            selected = instance.id == selectedId,
                            onSelect = { onSelect(instance) },
                            onEdit = { onEdit(instance) },
                            onPlay = { onPlay(instance) },
                            onDelete = { onDelete(instance) }
                        )
                    }
                }"""
new_list = """                else -> Column(
                    modifier = Modifier.fillMaxWidth(),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    filtered.forEach { instance ->
                        AnimatedVisibility(
                            visible = true,
                            enter = fadeIn(tween(240)) + slideInVertically(tween(260)) { it / 12 }
                        ) {
                            BLVVersionCard(
                                instance = instance,
                                selected = instance.id == selectedId,
                                onSelect = { onSelect(instance) },
                                onEdit = { onEdit(instance) },
                                onPlay = { onPlay(instance) },
                                onDelete = { onDelete(instance) }
                            )
                        }
                    }
                }"""
v = replace_once(versions, old_list, new_list, "put version cards in the same scroll container")
v = re.sub(r'(BLVEmptyPanel\([\s\S]*?modifier = )Modifier\.weight\(1f\)', r'\1Modifier.fillMaxWidth()', v, count=2)
versions.write_text(v, encoding="utf-8")

# 5. Game HUD / performance overlays: replace near-opaque black tiles with frosted white glass.
for path in (
    JAVA / "ui/control/BLFeaturesOverlay.kt",
    JAVA / "ui/control/BLCpuMonitorOverlay.kt",
):
    if not path.is_file():
        raise SystemExit(f"Game HUD overlay is missing: {path}")
    s = path.read_text(encoding="utf-8")
    s = s.replace("Color(0xEE141414)", "Color(0xBFEFF4F8)")
    s = s.replace("Color(0xFF292929)", "Color(0xA8E5EDF4)")
    s = s.replace("Color(0xFFBDBDBD)", "Color(0xFF526170)")
    if path.name == "BLFeaturesOverlay.kt":
        s = s.replace("color = if (active) Color(0xFF050505) else Color.White",
                      "color = Color(0xFF1E2A35)")
    path.write_text(s, encoding="utf-8")

# Verify the most important 1.2.0 invariants before handing control to Gradle.
if VERSION_FILE.read_text(encoding="utf-8").strip() != "1.2.0":
    raise SystemExit("BOUNTY CLIENT version marker is not 1.2.0.")
if "volume = 1f" not in (JAVA / "BLClientBMenu.kt").read_text(encoding="utf-8"):
    raise SystemExit("The in-game menu video/audio background remains muted.")
if "settings: LauncherSettings" not in menu.read_text(encoding="utf-8"):
    raise SystemExit("Old BL-Menu settings were not connected to the modern menu.")
if "gyroSmoothing" not in menu.read_text(encoding="utf-8") or "recordQuality" not in menu.read_text(encoding="utf-8"):
    raise SystemExit("Some legacy gyro or recording controls are still missing.")
print("BOUNTY CLIENT 1.2.0: version bumped; original video audio/loop retained; old gameplay settings wired into modern BL-Menu; versions page scrolling unified; HUD glass surfaces updated.")
