#!/usr/bin/env python3
"""BOUNTY Launcher 1.2.01: Settings Liquid Glass + device-aware keyboard/mouse controls."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
UI = JAVA / "ui/screens"
COMP = JAVA / "ui/components"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit("Required Settings source is missing: " + str(path))
    return path.read_text(encoding="utf-8")


def write(path: Path, source: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)


def matching_kotlin_brace(source: str, opening: int) -> int:
    """Find a Kotlin block's matching closing brace while skipping comments and literals."""
    if opening < 0 or opening >= len(source) or source[opening] != "{":
        raise SystemExit("Invalid Kotlin SettingsPage opening brace.")
    depth = 0
    state = "code"
    i = opening
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if state == "code":
            if source.startswith('"""', i):
                state = "raw"
                i += 3
                continue
            if ch == '"':
                state = "string"
            elif ch == "'":
                state = "char"
            elif ch == "/" and nxt == "/":
                state = "line"
                i += 2
                continue
            elif ch == "/" and nxt == "*":
                state = "block"
                i += 2
                continue
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return i
        elif state == "raw":
            if source.startswith('"""', i):
                state = "code"
                i += 3
                continue
        elif state == "string":
            if ch == "\\":
                i += 1
            elif ch == '"':
                state = "code"
        elif state == "char":
            if ch == "\\":
                i += 1
            elif ch == "'":
                state = "code"
        elif state == "line":
            if ch == "\n":
                state = "code"
        elif state == "block":
            if ch == "*" and nxt == "/":
                state = "code"
                i += 2
                continue
        i += 1
    raise SystemExit("Unclosed SettingsPage Kotlin block.")


def add_import(source: str, name: str) -> str:
    line = "import " + name
    if line in source:
        return source
    first = source.find("\n")
    if first < 0:
        raise SystemExit("Package declaration is missing while adding " + line)
    return source[:first + 1] + "\n" + line + "\n" + source[first + 1:]


# 1. Reusable, live input-device detection. Only non-virtual physical keyboards/mice count;
#    soft IMEs, touchscreen sources, and the phone's own virtual keyboard are excluded.
device_path = JAVA / "core/device/PhysicalInputDeviceChecker.kt"
device_source = r'''package com.israadev.nuxlauncher.core.device

import android.content.Context
import android.hardware.input.InputManager
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.view.InputDevice
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.ui.platform.LocalContext
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow

data class PhysicalInputAvailability(
    val keyboardConnected: Boolean = false,
    val mouseConnected: Boolean = false
)

object PhysicalInputDeviceChecker {
    private val _devices = MutableStateFlow(detectNow())
    val devices = _devices.asStateFlow()

    @Volatile private var initialized = false
    private var inputManager: InputManager? = null
    private val listener = object : InputManager.InputDeviceListener {
        override fun onInputDeviceAdded(deviceId: Int) = refresh()
        override fun onInputDeviceRemoved(deviceId: Int) = refresh()
        override fun onInputDeviceChanged(deviceId: Int) = refresh()
    }

    @Synchronized
    fun initialize(context: Context) {
        if (initialized) {
            refresh()
            return
        }
        val manager = context.applicationContext.getSystemService(Context.INPUT_SERVICE) as? InputManager
            ?: return
        inputManager = manager
        manager.registerInputDeviceListener(listener, Handler(Looper.getMainLooper()))
        initialized = true
        refresh()
    }

    fun refresh() {
        _devices.value = detectNow()
    }

    fun isPhysicalKeyboard(device: InputDevice): Boolean {
        if (device.isVirtual) return false
        if ((device.sources and InputDevice.SOURCE_KEYBOARD) != InputDevice.SOURCE_KEYBOARD) return false
        if ((device.sources and InputDevice.SOURCE_TOUCHSCREEN) == InputDevice.SOURCE_TOUCHSCREEN) return false
        return device.keyboardType == InputDevice.KEYBOARD_TYPE_ALPHABETIC ||
            (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q && device.isExternal)
    }

    fun isPhysicalMouse(device: InputDevice): Boolean =
        !device.isVirtual &&
            (device.sources and InputDevice.SOURCE_MOUSE) == InputDevice.SOURCE_MOUSE

    private fun detectNow(): PhysicalInputAvailability {
        return try {
            var keyboard = false
            var mouse = false
            for (id in InputDevice.getDeviceIds()) {
                val device = InputDevice.getDevice(id) ?: continue
                if (!keyboard && isPhysicalKeyboard(device)) keyboard = true
                if (!mouse && isPhysicalMouse(device)) mouse = true
                if (keyboard && mouse) break
            }
            PhysicalInputAvailability(keyboardConnected = keyboard, mouseConnected = mouse)
        } catch (_: Throwable) {
            PhysicalInputAvailability()
        }
    }
}

@Composable
fun rememberPhysicalInputAvailability(): PhysicalInputAvailability {
    val context = LocalContext.current.applicationContext
    LaunchedEffect(context) { PhysicalInputDeviceChecker.initialize(context) }
    return PhysicalInputDeviceChecker.devices.collectAsStateWithLifecycle().value
}
'''
if device_path.exists():
    existing = require(device_path)
    if "PhysicalInputAvailability" not in existing:
        raise SystemExit("A different PhysicalInputDeviceChecker.kt already exists.")
else:
    write(device_path, device_source)


# 2. Persist independent auto-hide choices for physical keyboard and mouse.
model_path = JAVA / "core/models/LauncherSettings.kt"
model = require(model_path)
model = replace_once(
    model,
    """    val physicalMouseCameraSpeed: Int = 100, // 20 - 300
    // Hotspot kursor per bentuk""",
    """    val physicalMouseCameraSpeed: Int = 100, // 20 - 300
    // Otomatis sembunyikan tombol layar saat perangkat fisik dipakai. Pilihan keyboard dan mouse terpisah.
    val hideTouchControlsOnPhysicalKeyboard: Boolean = true,
    val hideTouchControlsOnPhysicalMouse: Boolean = true,
    // Hotspot kursor per bentuk""",
    "persist physical keyboard/mouse control visibility preferences"
)
write(model_path, model)


# 3. Wrap the entire Settings route (including its dialogs) in the shared white-glass theme.
settings_path = UI / "SettingsScreen.kt"
settings = require(settings_path)
settings = add_import(settings, "com.israadev.nuxlauncher.core.device.rememberPhysicalInputAvailability")

signature = settings.find("@Composable\nfun SettingsScreen(")
body_start = settings.find("\n) {", signature)
end_marker = "\n}\n\n/** Keterangan baris info mouse dan keyboard fisik."
if signature < 0 or body_start < 0 or settings.count(end_marker) != 1:
    raise SystemExit("Cannot safely locate SettingsScreen body boundaries.")
if "BOUNTY_SETTINGS_LIQUID_SCOPE" not in settings:
    if "BLAccountTheme {" in settings:
        settings = settings.replace(
            "    BLAccountTheme {",
            "    // BOUNTY_SETTINGS_LIQUID_SCOPE: all Settings controls and dialogs use Home glass.\n    BLAccountTheme {",
            1
        )
    else:
        body_start += len("\n) {")
        settings = settings[:body_start] + """
    // BOUNTY_SETTINGS_LIQUID_SCOPE: all Settings controls and dialogs use Home glass.
    BLAccountTheme {
""" + settings[body_start:]
        settings = settings.replace(end_marker, "\n    }\n}\n\n/** Keterangan baris info mouse dan keyboard fisik.", 1)
# The marker may already be inside the Account theme after an earlier partial test.
if "BLAccountTheme {" not in settings:
    raise SystemExit("Settings Liquid Glass theme wrapper is missing.")


# Device presence is live (InputDeviceListener), while the two auto-hide preferences are persisted.
settings = replace_once(
    settings,
    "    val currentSettings by SettingsManager.settings.collectAsState()\n",
    "    val currentSettings by SettingsManager.settings.collectAsState()\n    val physicalInputs = rememberPhysicalInputAvailability()\n",
    "observe connected physical devices in Settings"
)
settings = replace_once(
    settings,
    """    var physicalCameraSpeed by remember(currentSettings.physicalMouseCameraSpeed) { mutableIntStateOf(currentSettings.physicalMouseCameraSpeed) }

    var resolutionRatio""",
    """    var physicalCameraSpeed by remember(currentSettings.physicalMouseCameraSpeed) { mutableIntStateOf(currentSettings.physicalMouseCameraSpeed) }
    var hideTouchKeyboard by remember(currentSettings.hideTouchControlsOnPhysicalKeyboard) {
        mutableStateOf(currentSettings.hideTouchControlsOnPhysicalKeyboard)
    }
    var hideTouchMouse by remember(currentSettings.hideTouchControlsOnPhysicalMouse) {
        mutableStateOf(currentSettings.hideTouchControlsOnPhysicalMouse)
    }

    var resolutionRatio""",
    "add local input visibility preferences"
)
settings = replace_once(
    settings,
    """            physicalMouseCameraSpeed = physicalCameraSpeed,
            resolutionRatio = resolutionRatio,""",
    """            physicalMouseCameraSpeed = physicalCameraSpeed,
            hideTouchControlsOnPhysicalKeyboard = hideTouchKeyboard,
            hideTouchControlsOnPhysicalMouse = hideTouchMouse,
            resolutionRatio = resolutionRatio,""",
    "persist input visibility preferences"
)
# These states are keyed to currentSettings, so a SettingsManager reset
# automatically restores the new preferences from the reset model.
for token in (
    "remember(currentSettings.hideTouchControlsOnPhysicalKeyboard)",
    "remember(currentSettings.hideTouchControlsOnPhysicalMouse)",
):
    if token not in settings:
        raise SystemExit("Physical input reset state is not bound to current Settings: " + token)


# Replace the old always-visible physical mouse controls with device-aware Client/Game sections.
old_controls = """                            SettingsGroup("Mouse dan keyboard") {
                                SettingFrame(
                                    "Langsung bisa dipakai",
                                    KEYBOARD_MOUSE_DESC
                                ) {
                                    Column(
                                        modifier = Modifier
                                            .fillMaxWidth()
                                            .padding(vertical = 9.dp)
                                    ) {
                                        SettingRowText(
                                            title = "Langsung bisa dipakai",
                                            desc = KEYBOARD_MOUSE_DESC
                                        )
                                    }
                                }
                            }

                            // Gambar, hotspot, dan ukuran kursor launcher (dipakai di menu game oleh jari, controller,
                            // dan mouse fisik). Gambar kustom didecode sekali dan disimpan; slider hanya menulis saat dilepas.
                            SettingsGroup("Penunjuk kursor") {
                                PointerSettingsCards(
                                    hotspots = currentSettings.pointerHotspots,
                                    onHotspotsChange = { map ->
                                        SettingsManager.updateSettings(
                                            context,
                                            SettingsManager.settings.value.copy(pointerHotspots = map)
                                        )
                                    }
                                )
                            }

                            SettingsGroup("Mouse fisik") {
                                SettingSwitchRow(
                                    title = "Pakai kursor sistem Android",
                                    desc = "Mati (bawaan): mouse menggerakkan kursor launcher di menu game, jadi gambar, ukuran, dan hotspot " +
                                        "kursor di atas berlaku. Nyalakan bila mouse lebih nyaman dengan penunjuk bawaan Android.",
                                    checked = physicalSystemPointer,
                                    onCheckedChange = {
                                        physicalSystemPointer = it
                                        commitSettings()
                                    }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Kecepatan kursor mouse",
                                    desc = "Pengali di atas sensitivitas kursor virtual, hanya untuk mouse fisik di menu game. 100% = sama.",
                                    valueText = "$physicalCursorSpeed%",
                                    value = physicalCursorSpeed.toFloat(),
                                    valueRange = 20f..300f,
                                    steps = 27,
                                    onValueChange = { physicalCursorSpeed = it.roundToInt() },
                                    onValueChangeFinished = { commitSettings() }
                                )
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Kecepatan kamera mouse",
                                    desc = "Pengali di atas sensitivitas kamera, hanya untuk mouse fisik saat bermain. 100% = sama.",
                                    valueText = "$physicalCameraSpeed%",
                                    value = physicalCameraSpeed.toFloat(),
                                    valueRange = 20f..300f,
                                    steps = 27,
                                    onValueChange = { physicalCameraSpeed = it.roundToInt() },
                                    onValueChangeFinished = { commitSettings() }
                                )
                            }

                            SettingsGroup("Makro") {
                                SettingActionRow(
                                    title = "Makro mouse dan keyboard",
                                    desc = "Jalankan makro dari klik mouse atau tombol keyboard fisik, misalnya Klik cepat (CPS booster) yang aktif selama klik kiri ditahan.",
                                    actionLabel = "Atur",
                                    onClick = { showPhysicalMacros = true }
                                )
                            }"""
new_controls = """                            SettingsGroup("Подключённые устройства") {
                                SettingFrame(
                                    "Состояние подключения",
                                    "Список обновляется автоматически при подключении и отключении USB/Bluetooth-устройств."
                                ) {
                                    Column(
                                        modifier = Modifier.fillMaxWidth().padding(vertical = 9.dp),
                                        verticalArrangement = Arrangement.spacedBy(9.dp)
                                    ) {
                                        Row(verticalAlignment = Alignment.CenterVertically) {
                                            SettingRowText(
                                                title = "Клавиатура",
                                                desc = if (physicalInputs.keyboardConnected) "Подключена · физические клавиши доступны"
                                                else "Не подключена",
                                                modifier = Modifier.weight(1f)
                                            )
                                            Spacer(Modifier.weight(1f))
                                            Text(
                                                if (physicalInputs.keyboardConnected) "Подключена" else "Нет",
                                                color = BLAccountColors.Secondary,
                                                fontWeight = FontWeight.SemiBold,
                                                fontSize = 12.sp
                                            )
                                        }
                                        SettingDivider()
                                        Row(verticalAlignment = Alignment.CenterVertically) {
                                            SettingRowText(
                                                title = "Мышь",
                                                desc = if (physicalInputs.mouseConnected) "Подключена · доступны кнопки и прокрутка"
                                                else "Не подключена",
                                                modifier = Modifier.weight(1f)
                                            )
                                            Spacer(Modifier.weight(1f))
                                            Text(
                                                if (physicalInputs.mouseConnected) "Подключена" else "Нет",
                                                color = BLAccountColors.Secondary,
                                                fontWeight = FontWeight.SemiBold,
                                                fontSize = 12.sp
                                            )
                                        }
                                    }
                                }
                            }

                            SettingsGroup("Указатель курсора в клиенте") {
                                SettingFrame(
                                    "Курсор меню",
                                    "Изображение и точки привязки используются сенсорным управлением, контроллером и физической мышью."
                                ) {
                                    PointerSettingsCards(
                                        hotspots = currentSettings.pointerHotspots,
                                        onHotspotsChange = { map ->
                                            SettingsManager.updateSettings(
                                                context,
                                                SettingsManager.settings.value.copy(pointerHotspots = map)
                                            )
                                        }
                                    )
                                }
                            }

                            SettingsGroup("Управление мышью в клиенте") {
                                if (physicalInputs.mouseConnected) {
                                    SettingSwitchRow(
                                        title = "Использовать системный курсор Android",
                                        desc = "Включает обычный указатель Android вместо курсора внутри лаунчера.",
                                        checked = physicalSystemPointer,
                                        onCheckedChange = {
                                            physicalSystemPointer = it
                                            commitSettings()
                                        }
                                    )
                                    SettingSliderRow(
                                        title = "Скорость курсора",
                                        desc = "Чувствительность физической мыши в меню лаунчера.",
                                        valueText = "$physicalCursorSpeed%",
                                        value = physicalCursorSpeed.toFloat(),
                                        valueRange = 20f..300f,
                                        steps = 27,
                                        onValueChange = { physicalCursorSpeed = it.roundToInt() },
                                        onValueChangeFinished = { commitSettings() }
                                    )
                                } else {
                                    SettingFrame(
                                        "Мышь не подключена",
                                        "Физические настройки мыши появятся автоматически после её подключения."
                                    ) {}
                                }
                            }

                            SettingsGroup("Управление в игре") {
                                SettingActionRow(
                                    title = "Экранные кнопки Minecraft",
                                    desc = "Выбери нужные кнопки, измени клавиши, размер, прозрачность, положение и режим показа (игра или меню).",
                                    actionLabel = "Настроить",
                                    filled = true,
                                    onClick = onOpenGuiEditor
                                )
                                if (physicalInputs.keyboardConnected) {
                                    SettingSwitchRow(
                                        title = "Скрывать сенсорные кнопки при работе клавиатуры",
                                        desc = "Когда физическая клавиатура используется, кнопки на экране автоматически скрываются. При отключении устройства они возвращаются.",
                                        checked = hideTouchKeyboard,
                                        onCheckedChange = {
                                            hideTouchKeyboard = it
                                            commitSettings()
                                        }
                                    )
                                }
                                if (physicalInputs.mouseConnected) {
                                    SettingSwitchRow(
                                        title = "Скрывать сенсорные кнопки при работе мыши",
                                        desc = "При движении, клике или прокрутке физической мышью сенсорные кнопки скрываются. После отключения мыши они возвращаются.",
                                        checked = hideTouchMouse,
                                        onCheckedChange = {
                                            hideTouchMouse = it
                                            commitSettings()
                                        }
                                    )
                                    SettingSliderRow(
                                        title = "Скорость камеры мыши",
                                        desc = "Чувствительность поворота камеры Minecraft при использовании физической мыши.",
                                        valueText = "$physicalCameraSpeed%",
                                        value = physicalCameraSpeed.toFloat(),
                                        valueRange = 20f..300f,
                                        steps = 27,
                                        onValueChange = { physicalCameraSpeed = it.roundToInt() },
                                        onValueChangeFinished = { commitSettings() }
                                    )
                                }
                                if (!physicalInputs.keyboardConnected && !physicalInputs.mouseConnected) {
                                    SettingFrame(
                                        "Внешние устройства не обнаружены",
                                        "Параметры клавиатуры, мыши и их сочетаний появятся только после подключения соответствующего устройства. Сенсорные кнопки Minecraft доступны и без них."
                                    ) {}
                                }
                            }

                            if (physicalInputs.keyboardConnected || physicalInputs.mouseConnected) {
                                SettingsGroup("Назначения физических кнопок") {
                                    if (physicalInputs.keyboardConnected) {
                                        SettingActionRow(
                                            title = "Клавиатура",
                                            desc = "Назначь макросы на подключённые физические клавиши и сочетания.",
                                            actionLabel = "Настроить",
                                            onClick = { showPhysicalMacros = true }
                                        )
                                    }
                                    if (physicalInputs.mouseConnected) {
                                        SettingActionRow(
                                            title = "Мышь",
                                            desc = "Назначь действия на левую, правую и среднюю кнопки подключённой мыши.",
                                            actionLabel = "Настроить",
                                            onClick = { showPhysicalMacros = true }
                                        )
                                    }
                                }
                            }"""
# Replace the current Keyboard & mouse page contents structurally. Earlier
# localization/layout migrations have changed the legacy Indonesian group labels.
settings_page_match = re.search(
    r"SettingsPage\((?:(?!SettingsPage\().)*?section\s*==\s*1\s*&&\s*controlTab\s*==\s*1(?:(?!SettingsPage\().)*?\)\s*\{",
    settings,
    re.S
)
if settings_page_match is None:
    raise SystemExit("Cannot locate the current Keyboard & mouse SettingsPage.")
page_content_start = settings_page_match.end()
page_next = settings.find("\n                        SettingsPage(", page_content_start)
if page_next < 0:
    raise SystemExit("Cannot locate the end of the Keyboard & mouse SettingsPage.")
first_group = settings.find("SettingsGroup(", page_content_start, page_next)
if first_group < 0:
    raise SystemExit("Keyboard & mouse SettingsPage has no SettingsGroup.")
if "onClick = onOpenCrosshair" not in settings[page_content_start:first_group + 900]:
    raise SystemExit("Crosshair entry is missing before the physical input groups.")
controls_start = settings.find("SettingsGroup(", first_group + len("SettingsGroup("), page_next)
if controls_start < 0:
    raise SystemExit("Cannot locate the existing physical keyboard/mouse groups.")
page_open = settings_page_match.end() - 1
page_close = matching_kotlin_brace(settings, page_open)
if page_close <= page_open or page_close >= page_next:
    raise SystemExit("Keyboard & mouse SettingsPage boundaries are inconsistent.")
# Replace the entire remaining page body structurally, not by indentation. This
# removes stale fragments left by earlier localization/theme migrations while
# preserving the Crosshair entry immediately before the device controls.
settings = settings[:controls_start] + new_controls + "\n" + settings[page_close:]
# Older Settings migrations can leave a stray "BL" token immediately before
# the first physical-device group. Strip only that exact orphaned prefix.
settings, orphan_bl_count = re.subn(
    r'(?m)^([ \t]*)BL[ \t]+(?=SettingsGroup\("Подключённые устройства"\))',
    r'\1',
    settings,
    count=1,
)
if re.search(r'(?m)^[ \t]*BL[ \t]+SettingsGroup\("Подключённые устройства"\)', settings):
    raise SystemExit("Orphaned BL token remains before the physical-device SettingsGroup.")
settings = replace_once(
    settings,
    "        PhysicalMacroDialog(onDismiss = { showPhysicalMacros = false })",
    """        PhysicalMacroDialog(
            onDismiss = { showPhysicalMacros = false },
            keyboardAvailable = physicalInputs.keyboardConnected,
            mouseAvailable = physicalInputs.mouseConnected
        )""",
    "pass live device availability to physical macro editor"
)


# All direct palette colors on Settings dialogs follow the account-scoped neutral white glass.
for old, new in (
    ("NuxColors.DarkGray", "if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else NuxColors.DarkGray"),
    ("NuxColors.GrayNeutral", "if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else NuxColors.GrayNeutral"),
    ("NuxColors.SurfaceInput", "if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.10f) else NuxColors.SurfaceInput"),
    ("NuxColors.SurfaceElevated", "if (LocalBLAccountDarkGlass.current) BLAccountColors.Card else NuxColors.SurfaceElevated"),
    ("NuxColors.CardBorder", "if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.30f) else NuxColors.CardBorder"),
    ("NuxColors.SageGreen", "if (LocalBLAccountDarkGlass.current) Color.White else NuxColors.SageGreen"),
    ("NuxColors.MintGreen", "if (LocalBLAccountDarkGlass.current) Color.White else NuxColors.MintGreen"),
    ("NuxColors.ForestGreen", "if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.16f) else NuxColors.ForestGreen"),
    ("NuxColors.YellowPale", "if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.16f) else NuxColors.YellowPale"),
    ("NuxColors.Yellow", "if (LocalBLAccountDarkGlass.current) Color.White else NuxColors.Yellow"),
    ("NuxColors.AmberDark", "if (LocalBLAccountDarkGlass.current) Color.White else NuxColors.AmberDark"),
    ("NuxColors.Amber", "if (LocalBLAccountDarkGlass.current) Color.White else NuxColors.Amber"),
):
    settings = re.sub(re.escape(old) + r"(?![A-Za-z0-9_])", lambda _: new, settings)

for token in (
    "BOUNTY_SETTINGS_LIQUID_SCOPE",
    "rememberPhysicalInputAvailability()",
    "hideTouchControlsOnPhysicalKeyboard = hideTouchKeyboard",
    "hideTouchControlsOnPhysicalMouse = hideTouchMouse",
    "Указатель курсора в клиенте",
    "Управление мышью в клиенте",
    "Управление в игре",
    "onClick = onOpenGuiEditor",
    "physicalInputs.keyboardConnected",
    "physicalInputs.mouseConnected",
    "showPhysicalMacros = true",
):
    if token not in settings:
        raise SystemExit("Settings device-aware / Liquid Glass validation failed: " + token)
settings_path.write_text(settings, encoding="utf-8")


# Physical macros and the key picker only expose input families that Android currently detects.
macro_path = UI / "PhysicalMacroDialog.kt"
macro = require(macro_path)
macro = replace_once(
    macro,
    "fun PhysicalMacroDialog(onDismiss: () -> Unit) {",
    "fun PhysicalMacroDialog(\n    onDismiss: () -> Unit,\n    keyboardAvailable: Boolean = true,\n    mouseAvailable: Boolean = true\n) {",
    "PhysicalMacroDialog input availability parameters"
)
macro = replace_once(
    macro,
    "    val current = list?.firstOrNull { it.macro.id == editingId }",
    """    val availableList = list?.filter { entry ->
        when {
            entry.trigger == PhysicalTrigger.NONE -> keyboardAvailable || mouseAvailable
            PhysicalTrigger.isMouse(entry.trigger) -> mouseAvailable
            else -> keyboardAvailable
        }
    }
    val current = availableList?.firstOrNull { it.macro.id == editingId }""",
    "hide macros triggered by disconnected device types"
)
macro = replace_once(
    macro,
    "                if (current == null && list != null) {",
    "                if (current == null && list != null && (keyboardAvailable || mouseAvailable)) {",
    "hide macro add action without physical input"
)
# Earlier UI migrations reflowed the macro list, so avoid a brittle full-block snapshot.
# Keep the existing loading/list/editor branches, but gate them behind live device presence.
if "Физическая клавиатура и мышь не подключены. Подключи устройство" not in macro:
    list_gate = re.search(r"(?m)^([ \t]*)if\s*\(list\s*==\s*null\)\s*\{", macro)
    if list_gate is None:
        raise SystemExit("Cannot locate the PhysicalMacroDialog list state branch.")
    indent = list_gate.group(1)
    empty_state = (
        indent + "if (!keyboardAvailable && !mouseAvailable) {\n"
        + indent + "    Text(\n"
        + indent + "        text = \"Физическая клавиатура и мышь не подключены. Подключи устройство, чтобы добавлять и менять назначения.\",\n"
        + indent + "        color = if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else NuxColors.GrayNeutral,\n"
        + indent + "        fontSize = 12.sp,\n"
        + indent + "        lineHeight = 17.sp,\n"
        + indent + "        modifier = Modifier.fillMaxWidth().padding(18.dp)\n"
        + indent + "    )\n"
        + indent + "} else if (list == null) {"
    )
    macro = macro[:list_gate.start()] + empty_state + macro[list_gate.end():]

# If the earlier list/editor migration did not replace the list source, apply it
# only to the MacroListPage argument, preserving the existing callbacks.
macro_list_call = macro.find("MacroListPage(")
if macro_list_call >= 0:
    macro_list_end = macro.find("\n                    )", macro_list_call)
    if macro_list_end < 0:
        macro_list_end = macro.find("\n                )", macro_list_call)
    if macro_list_end < 0:
        raise SystemExit("Cannot locate the end of MacroListPage arguments.")
    macro_list_block = macro[macro_list_call:macro_list_end]
    macro_list_block = re.sub(
        r"(?m)^(\s*list\s*=\s*)list\s*,\s*$",
        r"\1availableList.orEmpty(),",
        macro_list_block,
        count=1
    )
    macro = macro[:macro_list_call] + macro_list_block + macro[macro_list_end:]

if "availableList" not in macro or "Физическая клавиатура и мышь не подключены." not in macro:
    raise SystemExit("PhysicalMacroDialog device-aware list/editor gate was not installed.")
macro = replace_once(
    macro,
    """            mouseOptions = when {
                isTrigger -> TRIGGER_MOUSE_OPTIONS
                !isCombo && !isStep -> OUTPUT_MOUSE_OPTIONS
                else -> null
            },
            onDismiss = { pickerMode = null },""",
    """            mouseOptions = when {
                isTrigger && mouseAvailable -> TRIGGER_MOUSE_OPTIONS
                !isCombo && !isStep && mouseAvailable -> OUTPUT_MOUSE_OPTIONS
                else -> emptyList()
            },
            keyboardAvailable = keyboardAvailable,
            mouseAvailable = mouseAvailable,
            onDismiss = { pickerMode = null },""",
    "PhysicalMacroDialog filters unavailable mouse/key families"
)
write(macro_path, macro)

key_picker_path = JAVA / "ui/dialogs/NuxKeyPickerDialog.kt"
key_picker = require(key_picker_path)
key_picker = replace_once(
    key_picker,
    """    mouseOptions: List<KeyOption>? = null,
    title: String? = null
) {""",
    """    mouseOptions: List<KeyOption>? = null,
    title: String? = null,
    keyboardAvailable: Boolean = true,
    mouseAvailable: Boolean = true
) {""",
    "NuxKeyPickerDialog input availability parameters"
)
# Normalize the key-picker state by structural boundaries. The upstream dialog has
# been through several localization/theme migrations, so exact multiline snapshots are
# not a reliable anchor. Preserve the surrounding dialog and all callbacks.
key_picker_state_start = key_picker.find("    val mouseKeys = remember(")
if key_picker_state_start < 0:
    picker_signature = key_picker.find("fun NuxKeyPickerDialog(")
    picker_signature_end = key_picker.find(") {", picker_signature)
    if picker_signature < 0 or picker_signature_end < 0:
        raise SystemExit("Cannot locate the NuxKeyPickerDialog state boundary.")
    key_picker_state_start = picker_signature_end + len(") {")
    if key_picker[key_picker_state_start:key_picker_state_start + 1] == "\\n":
        key_picker_state_start += 1
key_picker_dialog_start = key_picker.find("NuxDialog(", key_picker_state_start)
if key_picker_dialog_start < 0:
    raise SystemExit("Cannot locate the NuxKeyPickerDialog surface after its state.")
if key_picker_state_start > key_picker_dialog_start:
    raise SystemExit("NuxKeyPickerDialog state boundaries are reversed.")
new_key_picker_state = """    val mouseKeys = remember(comboMode, mouseOptions, mouseAvailable) {
        if (comboMode || !mouseAvailable) emptyList()
        else mouseOptions ?: KeycodeCatalog.ALL_KEYS.filter { it.isMouseButton || it.isScroll }
    }
    val mouseTabIndex = if (keyboardAvailable) 2 else 0
    val tabTitles = remember(comboMode, keyboardAvailable, mouseAvailable) {
        buildList {
            if (keyboardAvailable) {
                add("Utama")
                add("Navigasi & Numpad")
            }
            if (!comboMode && mouseAvailable) add("Mouse")
        }
    }
    var tab by remember(comboMode, keyboardAvailable, mouseAvailable) {
        mutableIntStateOf(
            when {
                mouseKeys.any(isCurrent) -> mouseTabIndex
                keyboardAvailable && KeyboardLayout.NAV.hasCurrent(isCurrent) -> 1
                else -> 0
            }
        )
    }
"""
key_picker = (
    key_picker[:key_picker_state_start]
    + "\\n"
    + new_key_picker_state
    + key_picker[key_picker_dialog_start:]
)
# The tab row can safely remain empty when no physical device is connected.
# The content pane below displays the connect-a-device hint; avoid a layout-only
# rewrite whose sole purpose was to hide an empty row.

old_page_switch = """                when (tab) {
                    0 -> KeyboardPage(KeyboardLayout.MAIN, isCurrent, onPick)
                    1 -> KeyboardPage(KeyboardLayout.NAV, isCurrent, onPick)
                    else -> MousePage(mouseKeys, isCurrent, onPick)
                }"""
new_page_switch = """                when {
                    keyboardAvailable && tab == 0 -> KeyboardPage(KeyboardLayout.MAIN, isCurrent, onPick)
                    keyboardAvailable && tab == 1 -> KeyboardPage(KeyboardLayout.NAV, isCurrent, onPick)
                    !comboMode && mouseAvailable && tab == mouseTabIndex -> MousePage(mouseKeys, isCurrent, onPick)
                    else -> Text(
                        text = "Подключи физическую клавиатуру или мышь, чтобы выбрать их кнопки.",
                        color = BLAccountColors.Secondary,
                        fontSize = 12.sp,
                        textAlign = TextAlign.Center,
                        modifier = Modifier.fillMaxWidth().padding(20.dp)
                    )
                }"""
if new_page_switch not in key_picker:
    key_picker = replace_once(
        key_picker,
        old_page_switch,
        new_page_switch,
        "Show key picker page only for connected devices"
    )

write(key_picker_path, key_picker)

# The physical key chooser is a real Settings dialog: its keycaps, tabs and text also use Home glass.
key_picker = add_import(key_picker, "com.israadev.nuxlauncher.ui.screens.BLAccountColors")
key_picker = add_import(key_picker, "com.israadev.nuxlauncher.ui.screens.LocalBLAccountDarkGlass")
key_picker = add_import(key_picker, "com.israadev.nuxlauncher.ui.screens.blHomeGlass")
for old, new in (
    ("NuxColors.DarkGray", "if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else NuxColors.DarkGray"),
    ("NuxColors.GrayNeutral", "if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else NuxColors.GrayNeutral"),
    ("NuxColors.CardBorder", "if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.24f) else NuxColors.CardBorder"),
    ("NuxColors.Yellow", "if (LocalBLAccountDarkGlass.current) Color.White else NuxColors.Yellow"),
    ("NuxColors.SurfaceElevated", "if (LocalBLAccountDarkGlass.current) BLAccountColors.Card else NuxColors.SurfaceElevated"),
    ("NuxColors.Ink", "if (LocalBLAccountDarkGlass.current) Color.White else NuxColors.Ink"),
):
    key_picker = re.sub(re.escape(old) + r"(?![A-Za-z0-9_])", lambda _: new, key_picker)
# Normalize both key-tile composables by their function boundaries and preserve
# their existing click handlers. Earlier global theme migrations may rewrite colors
# and modifier chains, so do not depend on historical color expressions here.
def normalize_picker_surface(
    source: str,
    function_marker: str,
    next_marker: str | None,
    base_modifier: str,
    size_modifier: str | None,
    label: str
) -> str:
    start = source.find(function_marker)
    if start < 0:
        raise SystemExit("Cannot locate " + label + ".")
    end = source.find(next_marker, start + len(function_marker)) if next_marker else len(source)
    if end < 0:
        raise SystemExit("Cannot isolate " + label + ".")
    block = source[start:end]
    token = "Modifier.blHomeGlass(KEY_SHAPE, selected = current)"
    if token in block:
        return source
    modifier_at = block.find(base_modifier)
    if modifier_at < 0:
        raise SystemExit("Cannot locate the " + label + " modifier.")
    if size_modifier:
        size_at = block.find(size_modifier, modifier_at)
        if size_at < 0:
            raise SystemExit("Cannot locate the " + label + " size modifier.")
        insert_at = size_at + len(size_modifier)
        indent = "            "
        material = (
            "\n" + indent + ".then(\n"
            + indent + "    if (LocalBLAccountDarkGlass.current) Modifier.blHomeGlass(KEY_SHAPE, selected = current)\n"
            + indent + "    else Modifier.clip(KEY_SHAPE).background(Color.White.copy(alpha = 0.10f))\n"
            + indent + ")\n" + indent
        )
    else:
        insert_at = modifier_at + len(base_modifier)
        indent = "            "
        material = (
            "\n" + indent + ".then(\n"
            + indent + "    if (LocalBLAccountDarkGlass.current) Modifier.blHomeGlass(KEY_SHAPE, selected = current)\n"
            + indent + "    else Modifier.clip(KEY_SHAPE).background(Color.White.copy(alpha = 0.10f))\n"
            + indent + ")\n" + indent
        )
    click_at = block.find(".clickable(onClick = onClick)", insert_at)
    if click_at < 0:
        raise SystemExit("Cannot preserve the " + label + " click callback.")
    updated = block[:insert_at] + material + block[click_at:]
    return source[:start] + updated + source[end:]


key_picker = normalize_picker_surface(
    key_picker,
    "private fun KeyCapTile(",
    "\n@Composable\nprivate fun MousePage(",
    "modifier = Modifier",
    ".fillMaxSize()",
    "keyboard key tile"
)
key_picker = normalize_picker_surface(
    key_picker,
    "private fun MouseTile(",
    None,
    "modifier = modifier",
    None,
    "mouse key tile"
)
if "Modifier.blHomeGlass(KEY_SHAPE, selected = current)" not in key_picker:
    raise SystemExit("Keyboard and mouse key tiles were not normalized to Home glass.")
key_picker_path.write_text(key_picker, encoding="utf-8")

key_picker_path.write_text(key_picker, encoding="utf-8")

# Match the physical macro editor's cards, text, buttons and switches to the active Settings glass theme.
macro = require(macro_path)
macro = macro.replace(
    "color = NuxColors.DarkGray,",
    "color = if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else NuxColors.DarkGray,"
)
macro = macro.replace(
    "color = NuxColors.GrayNeutral,",
    "color = if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else NuxColors.GrayNeutral,"
)
macro = macro.replace(
    ".background(CardDark, CardShape)",
    ".then(if (LocalBLAccountDarkGlass.current) Modifier.blHomeGlass(CardShape) else Modifier.background(CardDark, CardShape))"
)
macro = macro.replace(".border(1.dp, LineDark, CardShape)", ".border(1.dp, if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.25f) else LineDark, CardShape)")
macro = macro.replace(".background(FieldDark, FieldShape)", ".background(if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.08f) else FieldDark, FieldShape)")
macro = macro.replace(".border(1.dp, LineDark, FieldShape)", ".border(1.dp, if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.28f) else LineDark, FieldShape)")
macro = macro.replace("color = if (noTrigger) WarnText else Color.White,", "color = if (noTrigger) (if (LocalBLAccountDarkGlass.current) Color(0xFFFF8585) else WarnText) else Color.White,")
macro = macro.replace("color = if (triggerName == null) WarnText else Color.White,", "color = if (triggerName == null) (if (LocalBLAccountDarkGlass.current) Color(0xFFFF8585) else WarnText) else Color.White,")
macro = macro.replace("color = NoteColor,", "color = if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else NoteColor,")
macro = macro.replace("color = NoteColor\n", "color = if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else NoteColor\n")
macro = macro.replace("color = GoldSoft,", "color = if (LocalBLAccountDarkGlass.current) Color.White else GoldSoft,")
macro = macro.replace("checkedThumbColor = Ink,", "checkedThumbColor = if (LocalBLAccountDarkGlass.current) Color.White else Ink,")
macro = macro.replace("checkedTrackColor = Gold,", "checkedTrackColor = if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.42f) else Gold,")
write(macro_path, macro)


# 4. Put the new Settings route into Dashboard's shared blurred wallpaper capture.
dashboard_path = UI / "DashboardScreen.kt"
dashboard = require(dashboard_path)
liquid_match = re.search(r'(?m)^[ \t]*val liquid = .*$', dashboard)
if liquid_match is None:
    raise SystemExit("Dashboard shared Liquid Glass condition is missing.")
liquid_line = liquid_match.group(0)
if 'currentTab == "settings"' not in liquid_line:
    if 'currentTab == "crosshair"' in liquid_line:
        liquid_line = liquid_line.replace(
            'currentTab == "crosshair" ||',
            'currentTab == "crosshair" || currentTab == "settings" ||',
            1
        )
    elif 'currentTab == "accounts"' in liquid_line:
        liquid_line = liquid_line.replace(
            'currentTab == "accounts" ||',
            'currentTab == "accounts" || currentTab == "settings" ||',
            1
        )
    elif 'currentTab == "versions" ||' in liquid_line:
        liquid_line = liquid_line.replace(
            'currentTab == "versions" ||',
            'currentTab == "versions" || currentTab == "settings" ||',
            1
        )
    else:
        raise SystemExit("Cannot safely enable the shared blurred wallpaper for Settings.")
    dashboard = dashboard[:liquid_match.start()] + liquid_line + dashboard[liquid_match.end():]
if 'LocalGlassBackdrop provides (if (liquid) blurBackdrop else null)' not in dashboard:
    raise SystemExit("Settings is not composed inside the shared Home wallpaper backdrop.")
dashboard_path.write_text(dashboard, encoding="utf-8")


# 5. Adapt the common Settings shell/components to Home's backdrop-sampling glass.
screen_parts_path = UI / "AmberScreenParts.kt"
screen_parts = require(screen_parts_path)
screen_parts = add_import(screen_parts, "androidx.compose.ui.graphics.Shape")
screen_parts = add_import(screen_parts, "androidx.compose.ui.graphics.Brush")

helper = r'''
@Composable
private fun settingsTextColor(normal: Color): Color =
    if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else normal

@Composable
private fun settingsMutedColor(normal: Color): Color =
    if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else normal

@Composable
private fun Modifier.settingsGlass(shape: androidx.compose.ui.graphics.Shape, selected: Boolean = false): Modifier =
    if (LocalBLAccountDarkGlass.current) blHomeGlass(shape, selected) else amberGlass(shape)

@Composable
private fun settingsAccentBrush(normal: Brush): Brush =
    if (LocalBLAccountDarkGlass.current) BLAccountColors.ButtonBrush else normal

'''
if "private fun Modifier.settingsGlass(" not in screen_parts:
    screen_parts = replace_once(
        screen_parts,
        "// =============================================================================\n// KOMPONEN KACA BERSAMA",
        helper + "// =============================================================================\n// KOMPONEN KACA BERSAMA",
        "insert Settings Home glass helpers"
    )

screen_parts = screen_parts.replace(".amberGlass(", ".settingsGlass(")
screen_parts = screen_parts.replace(
    ".background(AmberUi.SurfaceRaised, CircleShape)\n                        .border(1.dp, AmberUi.OutlineStrong, CircleShape)",
    ".settingsGlass(CircleShape, selected = true)"
)
screen_parts = screen_parts.replace(
    ".background(AmberUi.AccentBrush, CircleShape)\n                        .border(1.dp, AmberUi.AccentEdge, CircleShape)",
    ".settingsGlass(CircleShape, selected = true)"
)
screen_parts = screen_parts.replace(
    ".background(if (filled) AmberUi.AccentBrush else SolidColor(AmberUi.GhostFill), CircleShape)\n            .border(1.dp, if (danger) AmberUi.Danger.copy(alpha = 0.6f) else if (filled) AmberUi.AccentEdge else AmberUi.OutlineStrong, CircleShape)",
    ".settingsGlass(CircleShape, selected = filled)\n            .then(if (danger && LocalBLAccountDarkGlass.current) Modifier.border(1.dp, Color(0x88FF8585), CircleShape) else Modifier)"
)
color_map = {
    "AmberUi.TextDim": "settingsMutedColor(AmberUi.TextDim)",
    "AmberUi.Text": "settingsTextColor(AmberUi.Text)",
    "AmberUi.SurfaceRaised": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Card else AmberUi.SurfaceRaised",
    "AmberUi.OutlineStrong": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.30f) else AmberUi.OutlineStrong",
    "AmberUi.AccentSoft": "settingsMutedColor(AmberUi.AccentSoft)",
    "AmberUi.AccentEdge": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.44f) else AmberUi.AccentEdge",
    "AmberUi.Border": "if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.20f) else AmberUi.Border",
    "AmberUi.Danger": "if (LocalBLAccountDarkGlass.current) Color(0xFFFF8585) else AmberUi.Danger",
    "AmberUi.GhostFill": "if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.055f) else AmberUi.GhostFill",
    "AmberUi.AccentBrush": "settingsAccentBrush(AmberUi.AccentBrush)",
}
for old, new in color_map.items():
    screen_parts = re.sub(re.escape(old) + r"(?![A-Za-z0-9_])", lambda _: new, screen_parts)
# Selected surfaces and button fills should be glass, not a solid selected color.
screen_parts = screen_parts.replace(
    ".background(AmberUi.SurfaceRaised, CircleShape)\n                        .border(1.dp, if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.30f) else AmberUi.OutlineStrong, CircleShape)",
    ".settingsGlass(CircleShape, selected = true)"
)
screen_parts = screen_parts.replace(
    ".background(settingsAccentBrush(AmberUi.AccentBrush), CircleShape)\n                        .border(1.dp, if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.44f) else AmberUi.AccentEdge, CircleShape)",
    ".settingsGlass(CircleShape, selected = true)"
)
screen_parts = screen_parts.replace(
    ".background(if (filled) settingsAccentBrush(AmberUi.AccentBrush) else SolidColor(if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.055f) else AmberUi.GhostFill), CircleShape)\n            .border(1.dp, if (danger) (if (LocalBLAccountDarkGlass.current) Color(0xFFFF8585) else AmberUi.Danger).copy(alpha = 0.6f) else if (filled) (if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.44f) else AmberUi.AccentEdge) else if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.30f) else AmberUi.OutlineStrong, CircleShape)",
    ".settingsGlass(CircleShape, selected = filled)"
)
if "private fun Modifier.settingsGlass(" not in screen_parts or "BLAccountColors.Primary" not in screen_parts:
    raise SystemExit("AmberScreenParts shared Home glass helper validation failed.")
write(screen_parts_path, screen_parts)


# 6. White glass selection chips, text, switches, sliders, side tabs and input rows.
setting_parts_path = COMP / "NuxSettingParts.kt"
setting_parts = require(setting_parts_path)
setting_parts = add_import(setting_parts, "com.israadev.nuxlauncher.ui.screens.BLAccountColors")
setting_parts = add_import(setting_parts, "com.israadev.nuxlauncher.ui.screens.LocalBLAccountDarkGlass")
setting_parts = add_import(setting_parts, "com.israadev.nuxlauncher.ui.screens.blHomeGlass")


setting_helpers = r'''
@Composable
private fun settingsText(normal: Color): Color =
    if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else normal

@Composable
private fun settingsMuted(normal: Color): Color =
    if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else normal

@Composable
private fun Modifier.settingsChipSurface(shape: RoundedCornerShape, selected: Boolean): Modifier =
    if (LocalBLAccountDarkGlass.current) blHomeGlass(shape, selected) else this
'''
if "private fun settingsChipSurface(" not in setting_parts:
    setting_parts = replace_once(
        setting_parts,
        "/**\n * Bahan penyusun layar Pengaturan gaya baru:",
        setting_helpers + "\n/**\n * Bahan penyusun layar Pengaturan gaya baru:",
        "insert Settings row glass helpers"
    )

setting_parts = setting_parts.replace("color = AmberUi.TextDim,", "color = settingsMuted(AmberUi.TextDim),")
setting_parts = setting_parts.replace("color = AmberUi.Text,", "color = settingsText(AmberUi.Text),")
setting_parts = setting_parts.replace("color = if (warn) AmberUi.Danger else AmberUi.Text,", "color = if (warn) (if (LocalBLAccountDarkGlass.current) Color(0xFFFF8585) else AmberUi.Danger) else settingsText(AmberUi.Text),")
setting_parts = setting_parts.replace(
    ".background(AmberUi.Border)",
    ".background(if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = 0.20f) else AmberUi.Border)"
)

# Normalize selector and tab controls by composable boundaries. Earlier palette
# migrations can change their legacy colors/borders while leaving state and click logic intact.
def normalize_setting_chip(
    source: str,
    function_marker: str,
    next_marker: str,
    label: str
) -> str:
    start = source.find(function_marker)
    if start < 0:
        raise SystemExit("Cannot locate " + label + ".")
    end = source.find(next_marker, start + len(function_marker))
    if end < 0:
        raise SystemExit("Cannot isolate " + label + ".")
    block = source[start:end]
    token = "Modifier.blHomeGlass(shape, selected)"
    if token in block:
        return source
    modifier_at = block.find("modifier = modifier")
    height_at = block.find(".height(", modifier_at)
    if modifier_at < 0 or height_at < 0:
        raise SystemExit("Cannot locate the " + label + " size/modifier.")
    height_end = block.find(")", height_at)
    if height_end < 0:
        raise SystemExit("Cannot locate the " + label + " height value.")
    height_end += 1
    click_at = block.find(".clickable", height_end)
    if click_at < 0:
        raise SystemExit("Cannot preserve the " + label + " click handler.")
    indent = "            "
    glass = (
        "\n" + indent + ".then(\n"
        + indent + "    if (LocalBLAccountDarkGlass.current) Modifier.blHomeGlass(shape, selected)\n"
        + indent + "    else Modifier.clip(shape)\n"
        + indent + "        .background(Color.White.copy(alpha = 0.08f), shape)\n"
        + indent + "        .border(1.dp, Color.White.copy(alpha = 0.28f), shape)\n"
        + indent + ")\n" + indent
    )
    updated = block[:height_end] + glass + block[click_at:]
    return source[:start] + updated + source[end:]


setting_parts = normalize_setting_chip(
    setting_parts,
    "fun SettingChip(",
    "\n@Composable\nfun SettingTabBar(",
    "Settings selector chip"
)
setting_parts = normalize_setting_chip(
    setting_parts,
    "private fun SettingTabButton(",
    "\n@Composable\nfun SettingSwitchRow(",
    "Settings tab button"
)
# Switch and slider palette arguments are normalized by name so previous global
# palette changes cannot invalidate an otherwise healthy Settings source file.
def set_named_color_arg(source: str, name: str, value: str, label: str) -> str:
    pattern = re.compile(r"(?m)^(\s*" + re.escape(name) + r"\s*=\s*)(.*?)(,?)$")
    match = pattern.search(source)
    if match is None:
        if value in source:
            return source
        raise SystemExit("Cannot locate " + label + " color argument.")
    current = match.group(2).strip()
    if current == value:
        return source
    replacement = match.group(1) + value + match.group(3)
    return source[:match.start()] + replacement + source[match.end():]


for name, value, label in (
    ("checkedThumbColor", "Color.White", "checked switch thumb"),
    ("checkedTrackColor", "if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.42f) else AmberUi.Accent", "checked switch track"),
    ("checkedBorderColor", "if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.68f) else AmberUi.AccentEdge", "checked switch border"),
    ("uncheckedThumbColor", "if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.88f) else AmberUi.TextDim", "unchecked switch thumb"),
    ("uncheckedTrackColor", "if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.13f) else AmberUi.SurfaceRaised", "unchecked switch track"),
    ("uncheckedBorderColor", "if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.30f) else AmberUi.BorderStrong", "unchecked switch border"),
    ("thumbColor", "Color.White", "Settings slider thumb"),
    ("activeTrackColor", "if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.92f) else AmberUi.AccentSoft", "Settings slider active track"),
    ("inactiveTrackColor", "if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.24f) else AmberUi.BorderStrong", "Settings slider inactive track"),
):
    setting_parts = set_named_color_arg(setting_parts, name, value, label)

# Legacy side tabs, icon buttons and picker rows are also used by Settings dialogs.
setting_parts = setting_parts.replace(
    ".background(if (selected) NuxColors.YellowPale else Color.Transparent, shape)",
    ".then(if (LocalBLAccountDarkGlass.current) Modifier.blHomeGlass(shape, selected) else Modifier.background(if (selected) NuxColors.YellowPale else Color.Transparent, shape))"
)
setting_parts = setting_parts.replace(
    "if (selected) NuxColors.Yellow.copy(alpha = 0.45f) else Color.Transparent,",
    "if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = if (selected) 0.52f else 0.18f) else if (selected) NuxColors.Yellow.copy(alpha = 0.45f) else Color.Transparent,"
)
setting_parts = setting_parts.replace(
    "tint = if (selected) NuxColors.Yellow else NuxColors.GrayNeutral,",
    "tint = if (LocalBLAccountDarkGlass.current) Color.White else if (selected) NuxColors.Yellow else NuxColors.GrayNeutral,"
)
setting_parts = setting_parts.replace(
    "color = if (selected) NuxColors.Yellow else NuxColors.DarkGray,",
    "color = if (LocalBLAccountDarkGlass.current) Color.White else if (selected) NuxColors.Yellow else NuxColors.DarkGray,"
)
setting_parts = setting_parts.replace(
    ".background(NuxColors.SurfaceElevated, CircleShape)\n                        .border(NuxSizes.GlassBorder, NuxColors.CardBorder, CircleShape)",
    ".then(if (LocalBLAccountDarkGlass.current) Modifier.blHomeGlass(CircleShape) else Modifier.background(NuxColors.SurfaceElevated, CircleShape).border(NuxSizes.GlassBorder, NuxColors.CardBorder, CircleShape))"
)
setting_parts = setting_parts.replace(
    ".background(if (selected) NuxColors.YellowPale else NuxColors.SurfaceWhite, shape)",
    ".then(if (LocalBLAccountDarkGlass.current) Modifier.blHomeGlass(shape, selected) else Modifier.background(if (selected) NuxColors.YellowPale else NuxColors.SurfaceWhite, shape))"
)
setting_parts = setting_parts.replace(
    "if (selected) NuxColors.Yellow.copy(alpha = 0.55f) else NuxColors.CardBorder,",
    "if (LocalBLAccountDarkGlass.current) BLAccountColors.Border.copy(alpha = if (selected) 0.52f else 0.26f) else if (selected) NuxColors.Yellow.copy(alpha = 0.55f) else NuxColors.CardBorder,"
)
# Selected picker text is white in Settings theme.
setting_parts = setting_parts.replace(
    "color = if (selected) NuxColors.Yellow else NuxColors.DarkGray,",
    "color = if (LocalBLAccountDarkGlass.current) Color.White else if (selected) NuxColors.Yellow else NuxColors.DarkGray,"
)
setting_parts = re.sub(
    r"(?m)^(\s*tint\s*=\s*)tint,\s*$",
    r"\1if (LocalBLAccountDarkGlass.current) Color.White else tint,",
    setting_parts,
    count=1
)
if "BLAccountColors.Primary" not in setting_parts or "Modifier.blHomeGlass(shape, selected)" not in setting_parts:
    raise SystemExit("NuxSettingParts Home glass validation failed.")
write(setting_parts_path, setting_parts)


# 7. Make NuxButton follow the same white Home Liquid Glass material inside Settings.
nux_path = COMP / "NuxComponents.kt"
nux = require(nux_path)
if "import com.israadev.nuxlauncher.ui.screens.LocalBLAccountDarkGlass" not in nux:
    nux = add_import(nux, "com.israadev.nuxlauncher.ui.screens.LocalBLAccountDarkGlass")
if "import com.israadev.nuxlauncher.ui.screens.blHomeGlass" not in nux:
    nux = add_import(nux, "com.israadev.nuxlauncher.ui.screens.blHomeGlass")

# NuxButton was already converted to an account-scoped glassOrFill block by patch141
# and its fill colors were normalized by patch155. Do not expect the pre-migration
# background/textColor snapshot here; edit only its scoped surface and label color.
button_start = nux.find("fun NuxButton(")
button_end = nux.find("\n}\n", button_start)
if button_start < 0 or button_end < 0:
    raise SystemExit("Cannot locate the migrated NuxButton composable.")
button = nux[button_start:button_end]
glass_start = button.find("    val glassOrFill =")
if glass_start < 0:
    raise SystemExit("Migrated NuxButton glassOrFill surface is missing.")
glass_token = "Modifier.blHomeGlass(shape, selected = filled)"
if glass_token not in button[glass_start:]:
    glass_end_match = re.search(r"(?m)^    }$", button[glass_start:])
    if glass_end_match is None:
        raise SystemExit("Cannot isolate the migrated NuxButton glassOrFill expression.")
    glass_end = glass_start + glass_end_match.end()
    glass_replacement = """    val glassOrFill = if (accountDarkGlass) {
        Modifier.blHomeGlass(shape, selected = filled)
    } else if (filled && enabled) {
        Modifier.background(Color(0xFF353D47), shape)
    } else {
        Modifier.amberGlass(shape)
    }"""
    button = button[:glass_start] + glass_replacement + button[glass_end:]

# The previous account theme used ButtonText for filled controls. Home Liquid Glass is
# translucent white, so use the same primary readable text as Settings rows and cards.
resolved_start = button.find("    val resolvedTextColor =")
if resolved_start < 0:
    raise SystemExit("Migrated NuxButton resolvedTextColor expression is missing.")
resolved_end_match = re.search(r"(?m)^    } else textColor$", button[resolved_start:])
if resolved_end_match is not None:
    resolved_end = resolved_start + resolved_end_match.end()
    resolved_replacement = """    val resolvedTextColor = if (accountDarkGlass) {
        if (!enabled) BLAccountColors.Secondary.copy(alpha = 0.6f)
        else BLAccountColors.Primary
    } else textColor"""
    button = button[:resolved_start] + resolved_replacement + button[resolved_end:]

if "LocalContentColor provides resolvedTextColor" not in button:
    raise SystemExit("NuxButton no longer provides its resolved content color.")
if glass_token not in button:
    raise SystemExit("NuxButton did not receive the Home Liquid Glass surface.")
nux = nux[:button_start] + button + nux[button_end:]
write(nux_path, nux)


# 8. Settings route and the in-game overlay honor independent keyboard/mouse auto-hide preferences.
game_path = JAVA / "GameActivity.kt"
game = require(game_path)
game = add_import(game, "com.israadev.nuxlauncher.core.device.PhysicalInputDeviceChecker")
game = add_import(game, "androidx.lifecycle.compose.collectAsStateWithLifecycle")
game = add_import(game, "androidx.compose.runtime.LaunchedEffect")

# Track both physical devices independently. If a keyboard and mouse are connected
# together, unplugging one must not restore touch controls while the other still requires hiding.
if "private var controlsHiddenByPhysicalKeyboard = false" not in game:
    state_anchor = re.search(
        r"(?m)^(    private val isControlVisibleState = mutableStateOf\(true\))$",
        game
    )
    if state_anchor is None:
        raise SystemExit("Cannot locate GameActivity touch-control visibility state.")
    state_fields = """    private var controlsHiddenByPhysicalDevice = false
    private var controlsHiddenByPhysicalKeyboard = false
    private var controlsHiddenByPhysicalMouse = false
"""
    game = game[:state_anchor.end()] + "\n" + state_fields.rstrip() + game[state_anchor.end():]

# Apply the configured policy only to real physical keyboard/mouse events.
hide_start = game.find("    private fun hideControlsFor(reason: String) {")
if hide_start < 0:
    raise SystemExit("Cannot locate GameActivity hideControlsFor function.")
hide_end_match = re.search(r"(?m)^    }\s*$", game[hide_start:])
if hide_end_match is None:
    raise SystemExit("Cannot isolate GameActivity hideControlsFor function.")
hide_end = hide_start + hide_end_match.end()
hide_function = """    private fun hideControlsFor(reason: String) {
        val settings = SettingsManager.settings.value
        val keyboardInput = reason.startsWith("keyboard fisik")
        val mouseInput = reason.startsWith("mouse fisik")
        if (keyboardInput && !settings.hideTouchControlsOnPhysicalKeyboard) return
        if (mouseInput && !settings.hideTouchControlsOnPhysicalMouse) return

        // Do not turn a manually hidden touch layer into an auto-restored one.
        if (!isControlVisibleState.value && !controlsHiddenByPhysicalDevice) return
        if (keyboardInput) controlsHiddenByPhysicalKeyboard = true
        if (mouseInput) controlsHiddenByPhysicalMouse = true
        if (!isControlVisibleState.value) return

        controlsHiddenByPhysicalDevice = keyboardInput || mouseInput
        isControlVisibleState.value = false
        noteControlsHidden(reason)
    }"""
game = game[:hide_start] + hide_function + game[hide_end:]

# Initialize live device detection once per GameActivity.
if "PhysicalInputDeviceChecker.initialize(this)" not in game:
    checker_match = re.search(r"(?m)^(\s*)PhysicalMouseChecker\.initChecker\(this\)\s*$", game)
    if checker_match is None:
        raise SystemExit("Cannot locate physical mouse detector initialization.")
    indent = checker_match.group(1)
    game = (
        game[:checker_match.end()]
        + "\n"
        + indent
        + "PhysicalInputDeviceChecker.initialize(this)"
        + game[checker_match.end():]
    )

# Observe hot-plug and preference changes inside the existing Compose root.
if "PhysicalInputDeviceChecker.devices.collectAsStateWithLifecycle()" not in game:
    compose_start = game.find("val composeView = ComposeView(this).apply {")
    if compose_start < 0:
        raise SystemExit("Cannot locate GameActivity ComposeView root.")
    set_content = game.find("setContent {", compose_start)
    focus_provider = game.find("GamepadFocusProvider {", set_content)
    if set_content < 0 or focus_provider < 0:
        raise SystemExit("Cannot locate GameActivity Compose content boundary.")
    device_observer = """              val physicalInputs by PhysicalInputDeviceChecker.devices.collectAsStateWithLifecycle()
              val inputSettings by SettingsManager.settings.collectAsStateWithLifecycle()
              LaunchedEffect(
                  physicalInputs,
                  inputSettings.hideTouchControlsOnPhysicalKeyboard,
                  inputSettings.hideTouchControlsOnPhysicalMouse
              ) {
                  val keyboardStillRequiresHiddenControls =
                      controlsHiddenByPhysicalKeyboard &&
                          physicalInputs.keyboardConnected &&
                          inputSettings.hideTouchControlsOnPhysicalKeyboard
                  val mouseStillRequiresHiddenControls =
                      controlsHiddenByPhysicalMouse &&
                          physicalInputs.mouseConnected &&
                          inputSettings.hideTouchControlsOnPhysicalMouse
                  if (!keyboardStillRequiresHiddenControls &&
                      !mouseStillRequiresHiddenControls &&
                      controlsHiddenByPhysicalDevice
                  ) {
                      controlsHiddenByPhysicalDevice = false
                      controlsHiddenByPhysicalKeyboard = false
                      controlsHiddenByPhysicalMouse = false
                      isControlVisibleState.value = true
                      try {
                          LoggerBridge.append("▷ [Контрол] Сенсорные кнопки возвращены: физическая клавиатура/мышь отключена или авто-скрытие выключено")
                      } catch (_: Throwable) {
                      }
                  }
              }
"""
    game = game[:focus_provider] + device_observer + game[focus_provider:]

# Route the touch-overlay mouse detector through the same independent auto-hide policy.
on_mouse_start = game.find("            onMouse = {")
if on_mouse_start < 0:
    raise SystemExit("Cannot locate SwitchableMouseLayout onMouse callback.")
on_mouse_end = game.find("            onTouch = {", on_mouse_start)
if on_mouse_end < 0:
    raise SystemExit("Cannot locate SwitchableMouseLayout onTouch callback boundary.")
mouse_block = game[on_mouse_start:on_mouse_end]
if 'hideControlsFor("mouse fisik (lapisan sentuh)")' not in mouse_block:
    game = (
        game[:on_mouse_start]
        + """            onMouse = {
                isPhysicalMouseMode = true
                hideControlsFor("mouse fisik (lapisan sentuh)")
            },
"""
        + game[on_mouse_end:]
    )

# A manual visibility toggle cancels the automatic restore obligation.
toggle_pattern = re.compile(r"(?m)^(\s*)onToggleControls = \{ isControlVisible = !isControlVisible \},$")
toggle_replacement = r"\1onToggleControls = { controlsHiddenByPhysicalDevice = false; controlsHiddenByPhysicalKeyboard = false; controlsHiddenByPhysicalMouse = false; isControlVisible = !isControlVisible },"
game, toggle_count = toggle_pattern.subn(toggle_replacement, game, count=1)
if toggle_count == 0 and "controlsHiddenByPhysicalKeyboard = false; controlsHiddenByPhysicalMouse = false; isControlVisible = !isControlVisible" not in game:
    raise SystemExit("Cannot locate manual touch-control visibility toggle.")
write(game_path, game)


# 9. Verify Settings, device-aware UI, GameActivity policy, and shared backdrop.
screen_parts = require(screen_parts_path)
setting_parts = require(setting_parts_path)
dashboard = require(dashboard_path)
for token in (
    "hideTouchControlsOnPhysicalKeyboard = hideTouchKeyboard",
    "hideTouchControlsOnPhysicalMouse = hideTouchMouse",
    "physicalInputs.keyboardConnected",
    "physicalInputs.mouseConnected",
    'SettingsGroup("Указатель курсора в клиенте")',
    'SettingsGroup("Управление мышью в клиенте")',
    'SettingsGroup("Управление в игре")',
    'SettingsGroup("Назначения физических кнопок")',
    "SettingActionRow(",
    "onClick = onOpenGuiEditor",
    "keyboardAvailable = physicalInputs.keyboardConnected",
    "mouseAvailable = physicalInputs.mouseConnected",
    'title = "Настроить прицел"',
):
    if token not in settings:
        raise SystemExit("Settings feature validation failed: " + token)
for token in (
    "LocalBLAccountDarkGlass.current",
    "blHomeGlass",
    "settingsGlass",
):
    if token not in screen_parts:
        raise SystemExit("Settings shell glass validation failed: " + token)
for token in (
    "LocalBLAccountDarkGlass.current",
    "Modifier.blHomeGlass(shape, selected)",
    "SwitchDefaults.colors(",
    "SliderDefaults.colors(",
):
    if token not in setting_parts:
        raise SystemExit("Settings row glass validation failed: " + token)
for token in (
    "val availableList = list?.filter { entry ->",
    "PhysicalTrigger.isMouse(entry.trigger)",
    "list = availableList.orEmpty()",
    "keyboardAvailable = keyboardAvailable",
    "mouseAvailable = mouseAvailable",
):
    if token not in macro:
        raise SystemExit("Physical macro device filtering validation failed: " + token)
for token in (
    "keyboardAvailable: Boolean = true",
    "mouseAvailable: Boolean = true",
    "buildList {",
    "if (keyboardAvailable)",
    "if (!comboMode && mouseAvailable)",
    "MousePage(mouseKeys, isCurrent, onPick)",
):
    if token not in key_picker:
        raise SystemExit("Physical key picker filtering validation failed: " + token)
for token in (
    "settings.hideTouchControlsOnPhysicalKeyboard",
    "settings.hideTouchControlsOnPhysicalMouse",
    "controlsHiddenByPhysicalDevice",
    "PhysicalInputDeviceChecker.devices.collectAsStateWithLifecycle()",
):
    if token not in game:
        raise SystemExit("Game input policy validation failed: " + token)
if 'currentTab == "settings"' not in re.search(r'(?m)^[ \t]*val liquid = .*$', dashboard).group(0):
    raise SystemExit("Settings shared wallpaper blur condition is missing.")
if "amberGlass(" in screen_parts and "LocalBLAccountDarkGlass.current" not in screen_parts:
    raise SystemExit("Settings shell fell back to the old opaque theme.")

print(
    "New World Craft 1.2.02: Settings now samples the same blurred user wallpaper as Home. "
    "Cards, section labels, tabs, switches, sliders, search, buttons and dialogs use white translucent glass. "
    "Added live USB/Bluetooth keyboard/mouse detection, separate Launcher and Minecraft control groups, "
    "per-device auto-hide switches, and shortcuts to the existing screen-button editor and physical macro editor. "
    "Device-only settings disappear when the device is not connected. GameActivity respects both preferences "
    "and restores automatically hidden touch controls when the relevant device is disconnected. No APK built."
)
