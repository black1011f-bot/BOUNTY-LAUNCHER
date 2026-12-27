#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.54: PUBG-style gyro profiles and Smart Chat for Android."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
VERSION_FILE = ROOT / "BL_CLIENT_VERSION"

if VERSION_FILE.read_text(encoding="utf-8").strip() != "1.0.53":
    raise SystemExit("Expected BL_CLIENT_VERSION 1.0.53 before patch 1.0.54.")

def read(rel: str) -> str:
    path = JAVA / rel
    if not path.is_file():
        raise SystemExit("Required Android source missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, data: str) -> None:
    path = JAVA / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding="utf-8")

def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(label + ": expected exactly one anchor, found " + str(count))
    return source.replace(old, new, 1)

def add_import(source: str, name: str) -> str:
    line = "import " + name
    if line in source:
        return source
    first = source.find("\n")
    if first < 0:
        raise SystemExit("Missing Kotlin package declaration while adding " + line)
    return source[:first + 1] + "\n" + line + "\n" + source[first + 1:]

# 1) Increment package metadata without changing the existing application ID or signer.
gradle_path = APP / "build.gradle.kts"
gradle = gradle_path.read_text(encoding="utf-8")
gradle, count = re.subn(r"(?m)^(\s*versionCode\s*=\s*)1000053\s*$", r"\g<1>1000054", gradle)
if count == 0 and "versionCode = 1000054" not in gradle:
    raise SystemExit("Could not bump Android versionCode 1000053 -> 1000054.")
gradle = gradle.replace('?: "1.0.53"', '?: "1.0.54"')
if '?: "1.0.54"' not in gradle:
    raise SystemExit("Could not set Android versionName to 1.0.54.")
if 'applicationId = "com.bountygaming.blclient"' not in gradle:
    raise SystemExit("BOUNTY CLIENT application ID changed unexpectedly.")
# This CI produces a side-by-side test APK, never an update to the stable installation.
# The separate package ID lets the workflow use a fresh CI debug certificate safely.
if 'applicationIdSuffix = ".featuretest"' not in gradle:
    gradle = once(
        gradle,
        '        release {\n            isMinifyEnabled = true',
        '        release {\n            applicationIdSuffix = ".featuretest"\n            isMinifyEnabled = true',
        "isolate feature-test Android package"
    )
gradle_path.write_text(gradle, encoding="utf-8")
VERSION_FILE.write_text("1.0.54\n", encoding="utf-8")

# 2) Persistent, backward-compatible gyro profiles.
model = read("core/models/LauncherSettings.kt")
gyro_field = re.search(r"(?m)^(\s*val gyroSmoothing: Int\s*=\s*[^,\n]+,[^\n]*)$", model)
if not gyro_field:
    gyro_lines = [line for line in model.splitlines() if "gyro" in line.lower()]
    raise SystemExit("Could not locate gyroSmoothing in LauncherSettings.kt. Existing gyro fields: " + repr(gyro_lines))
gyro_additions = """    // Gyroscope profiles: ALWAYS, AIM (right mouse / use button), CUSTOM (dedicated on-screen toggle).
    val gyroActivationMode: String = "ALWAYS",
    val gyroProfileVersion: Int = 0, // 0 = migrate the previous single sensitivity once.
    val gyroSensitivityX: Int = 100,
    val gyroSensitivityY: Int = 100,
    val gyroAimSensitivityX: Int = 100,
    val gyroAimSensitivityY: Int = 100,
    val gyroCustomSensitivityX: Int = 100,
    val gyroCustomSensitivityY: Int = 100,
    val gyroDeadZone: Int = 12, // 0 - 50; 12 preserves the previous built-in threshold.
    val gyroCalibrationX: Float = 0f,
    val gyroCalibrationY: Float = 0f,"""
if "gyroActivationMode" not in model:
    model = model.replace(gyro_field.group(0), gyro_field.group(0) + "\n" + gyro_additions, 1)
write("core/models/LauncherSettings.kt", model)

# 3) Extend the existing gyro sensor path; do not register a second SensorManager listener.
gyro = read("core/controls/GyroLook.kt")
gyro = once(
    gyro,
    '    private var pendY = 0f\n',
    '''    private var pendY = 0f
    private var gyroBiasX = 0f
    private var gyroBiasY = 0f
    private var calibrationSamplesRemaining = 0
    private var stopWhenCalibrationCompletes = false
    private var calibrationSumX = 0.0
    private var calibrationSumY = 0.0
''',
    "gyro calibration state"
)
gyro = once(
    gyro,
    '''        if (running) return
        synchronized(lock) { resetLocked() }
''',
    '''        if (running) return
        activeInstance = this
        synchronized(lock) {
            resetLocked()
            val saved = SettingsManager.settings.value
            gyroBiasX = saved.gyroCalibrationX
            gyroBiasY = saved.gyroCalibrationY
            calibrationSamplesRemaining = 0
        }
''',
    "restore saved gyro calibration at start"
)
gyro = once(
    gyro,
    '''        val wasRunning = running
        running = false
''',
    '''        val wasRunning = running
        running = false
        if (activeInstance === this) activeInstance = null
        aimingPressed = false
''',
    "release active gyro instance"
)
gyro = once(
    gyro,
    '''    override fun onAccuracyChanged(changed: Sensor?, accuracy: Int) = Unit

    override fun onSensorChanged(event: SensorEvent) {
''',
    '''    override fun onAccuracyChanged(changed: Sensor?, accuracy: Int) = Unit

    /** Calibrate sensor bias while the phone is held still; orientation fallback is re-centered. */
    fun calibrate(stopAfter: Boolean = false) {
        synchronized(lock) {
            stopWhenCalibrationCompletes = stopAfter
            if (kind == Kind.ORIENTATION) {
                havePrevQuat = false
                filterX.reset()
                filterY.reset()
                rawX = 0.0
                rawY = 0.0
                outX = 0.0
                outY = 0.0
                if (stopWhenCalibrationCompletes) mainHandler.post { stopWhenCalibrationCompletes = false; stop() }
                return
            }
            calibrationSumX = 0.0
            calibrationSumY = 0.0
            calibrationSamplesRemaining = CALIBRATION_SAMPLES
        }
    }

    /** Clear saved bias and re-center the orientation fallback. */
    fun resetCalibration() {
        synchronized(lock) {
            gyroBiasX = 0f
            gyroBiasY = 0f
            calibrationSamplesRemaining = 0
            calibrationSumX = 0.0
            calibrationSumY = 0.0
            havePrevQuat = false
            filterX.reset()
            filterY.reset()
            rawX = 0.0
            rawY = 0.0
            outX = 0.0
            outY = 0.0
        }
        mainHandler.post {
            val current = SettingsManager.settings.value
            SettingsManager.updateSettings(context, current.copy(gyroCalibrationX = 0f, gyroCalibrationY = 0f))
        }
    }

    override fun onSensorChanged(event: SensorEvent) {
''',
    "gyro calibration controls"
)
gyro = once(
    gyro,
    '''        val now = event.timestamp
        val prev = lastNs
        lastNs = now
        val dt = if (prev == 0L) 0f else ((now - prev) / 1_000_000_000f)
        val v = event.values

        // Putaran HP''',
    '''        val now = event.timestamp
        val prev = lastNs
        lastNs = now
        val dt = if (prev == 0L) 0f else ((now - prev) / 1_000_000_000f)
        val v = event.values
        val s = SettingsManager.settings.value
        if (!s.gyroEnabled && calibrationSamplesRemaining <= 0) return false
        val modeActive = when (s.gyroActivationMode) {
            "AIM" -> aimingPressed
            "CUSTOM" -> customActivated
            else -> true
        }

        // Putaran HP''',
    "activate gyro only in selected profile"
)
gyro = once(
    gyro,
    '''            gx = deadZone(v[0]) * dt
            gy = deadZone(v[1]) * dt
''',
    '''            if (calibrationSamplesRemaining > 0) {
                calibrationSumX += v[0]
                calibrationSumY += v[1]
                calibrationSamplesRemaining--
                if (calibrationSamplesRemaining == 0) {
                    gyroBiasX = (calibrationSumX / CALIBRATION_SAMPLES).toFloat()
                    gyroBiasY = (calibrationSumY / CALIBRATION_SAMPLES).toFloat()
                    val savedX = gyroBiasX
                    val savedY = gyroBiasY
                    mainHandler.post {
                        val current = SettingsManager.settings.value
                        SettingsManager.updateSettings(
                            context,
                            current.copy(gyroCalibrationX = savedX, gyroCalibrationY = savedY)
                        )
                    }
                    if (stopWhenCalibrationCompletes) {
                        mainHandler.post { stopWhenCalibrationCompletes = false; stop() }
                    }
                }
                return false
            }
            gx = deadZone(v[0] - gyroBiasX, s.gyroDeadZone) * dt
            gy = deadZone(v[1] - gyroBiasY, s.gyroDeadZone) * dt
''',
    "apply dead zone and sensor bias"
)
gyro = once(
    gyro,
    '''            gx = rx * k
            gy = ry * k
''',
    '''            gx = deadZone((rx * k) / dt, s.gyroDeadZone) * dt
            gy = deadZone((ry * k) / dt, s.gyroDeadZone) * dt
''',
    "apply configurable dead zone to orientation sensors"
)
gyro = once(
    gyro,
    '''        val s = SettingsManager.settings.value
        if (!s.gyroEnabled) return false

        // Ke sumbu layar''',
    '''        if (!modeActive) return false

        // Ke sumbu layar''',
    "remove duplicate settings read"
)
gyro = once(
    gyro,
    '''        val gain = BASE_PIXELS_PER_RADIAN * (s.gyroSensitivity.coerceIn(25, 400) / 100f)
        moveX = (mx * gain).toFloat()
        moveY = (my * gain * (if (s.gyroInvertY) -1f else 1f)).toFloat()
''',
    '''        val (sensitivityX, sensitivityY) = when (s.gyroActivationMode) {
            "AIM" -> s.gyroAimSensitivityX to s.gyroAimSensitivityY
            "CUSTOM" -> s.gyroCustomSensitivityX to s.gyroCustomSensitivityY
            else -> if (s.gyroProfileVersion < 1) {
                s.gyroSensitivity to s.gyroSensitivity
            } else {
                s.gyroSensitivityX to s.gyroSensitivityY
            }
        }
        val gainX = BASE_PIXELS_PER_RADIAN * (sensitivityX.coerceIn(25, 400) / 100f)
        val gainY = BASE_PIXELS_PER_RADIAN * (sensitivityY.coerceIn(25, 400) / 100f)
        moveX = (mx * gainX).toFloat()
        moveY = (my * gainY * (if (s.gyroInvertY) -1f else 1f)).toFloat()
''',
    "independent axis and mode sensitivity"
)
gyro = once(
    gyro,
    '''    private fun deadZone(v: Float): Float {
        val a = abs(v)
        return if (a <= DEAD_ZONE_RAD_PER_SEC) 0f else (a - DEAD_ZONE_RAD_PER_SEC) * sign(v)
    }
''',
    '''    private fun deadZone(v: Float, strength: Int): Float {
        val threshold = DEAD_ZONE_RAD_PER_SEC * (strength.coerceIn(0, 50) / 12f)
        val a = abs(v)
        return if (a <= threshold) 0f else (a - threshold) * sign(v)
    }
''',
    "configurable gyro dead zone"
)
gyro = once(
    gyro,
    '''    companion object {
        /** Jenis sumber gerakan yang dipakai HP ini, tanpa mendaftarkan sensor apa pun. */
''',
    '''    companion object {
        private const val CALIBRATION_SAMPLES = 120
        @Volatile private var activeInstance: GyroLook? = null
        @Volatile private var aimingPressed = false
        @Volatile private var customActivated = false

        @JvmStatic fun setAimingPressed(pressed: Boolean) { aimingPressed = pressed }
        @JvmStatic fun setCustomActivation(active: Boolean) { customActivated = active }
        @JvmStatic fun calibrateActive() { activeInstance?.calibrate() }
        @JvmStatic fun resetCalibrationActive() { activeInstance?.resetCalibration() }

        /** Jenis sumber gerakan yang dipakai HP ini, tanpa mendaftarkan sensor apa pun. */
''',
    "gyro activation and calibration API"
)
gyro = once(
    gyro,
    '''        private const val DEAD_ZONE_RAD_PER_SEC = 0.012f
''',
    '''        private const val DEAD_ZONE_RAD_PER_SEC = 0.012f
''',
    "preserve default gyro dead zone"
)
write("core/controls/GyroLook.kt", gyro)

# 4) The aim profile follows the actual right-mouse/use input, including touch control buttons.
overlay = read("ui/control/ControlOverlay.kt")
overlay = add_import(overlay, "com.israadev.nuxlauncher.core.controls.GyroLook")
overlay = once(
    overlay,
    '''        if (button.isMouseButton) {
            CallbackBridge.putMouseEvent(button.mouseButton, down)
''',
    '''        if (button.isMouseButton) {
            if (button.mouseButton == LwjglGlfwKeycode.GLFW_MOUSE_BUTTON_RIGHT) {
                GyroLook.setAimingPressed(down)
            }
            CallbackBridge.putMouseEvent(button.mouseButton, down)
''',
    "track aim input from touch controls"
)
overlay = once(
    overlay,
    '''    override fun mouse(button: Int, down: Boolean) {
        CallbackBridge.putMouseEvent(button, down)
    }
''',
    '''    override fun mouse(button: Int, down: Boolean) {
        if (button == LwjglGlfwKeycode.GLFW_MOUSE_BUTTON_RIGHT) GyroLook.setAimingPressed(down)
        CallbackBridge.putMouseEvent(button, down)
    }
''',
    "track aim input from macro bridge"
)
write("ui/control/ControlOverlay.kt", overlay)

menu_mouse = read("ui/control/MenuMouse.kt")
menu_mouse = add_import(menu_mouse, "com.israadev.nuxlauncher.core.controls.GyroLook")
menu_mouse = add_import(menu_mouse, "com.movtery.inputmap.keycodes.LwjglGlfwKeycode")
menu_mouse = once(
    menu_mouse,
    '''        if (PhysicalMacroTriggers.onMouse(glfw, pressed)) return
        if (glfw < 0 || glfw > 30) {
''',
    '''        if (PhysicalMacroTriggers.onMouse(glfw, pressed)) return
        if (glfw == LwjglGlfwKeycode.GLFW_MOUSE_BUTTON_RIGHT) GyroLook.setAimingPressed(pressed)
        if (glfw < 0 || glfw > 30) {
''',
    "track aim input from physical mouse"
)
write("ui/control/MenuMouse.kt", menu_mouse)

# 5) Settings UI: three activation modes, independent X/Y controls, dead zone and calibration.
settings = read("ui/screens/SettingsScreen.kt")
settings = once(
    settings,
    '''    val gyroKind = remember { GyroLook.detect(context) }
''',
    '''    val gyroKind = remember { GyroLook.detect(context) }
    val gyroCalibrationController = remember { GyroLook(context) { false } }
    DisposableEffect(gyroCalibrationController) {
        onDispose { gyroCalibrationController.stop() }
    }
''',
    "add standalone gyro calibration controller"
)

settings = once(
    settings,
    '''    var gyroSmoothing by remember(currentSettings.gyroSmoothing) { mutableIntStateOf(currentSettings.gyroSmoothing) }
    var controlOpacity''',
    '''    var gyroSmoothing by remember(currentSettings.gyroSmoothing) { mutableIntStateOf(currentSettings.gyroSmoothing) }
    var gyroActivationMode by remember(currentSettings.gyroActivationMode) { mutableStateOf(currentSettings.gyroActivationMode) }
    var gyroSensitivityX by remember(currentSettings.gyroSensitivityX, currentSettings.gyroSensitivity, currentSettings.gyroProfileVersion) {
        mutableIntStateOf(if (currentSettings.gyroProfileVersion < 1) currentSettings.gyroSensitivity else currentSettings.gyroSensitivityX)
    }
    var gyroSensitivityY by remember(currentSettings.gyroSensitivityY, currentSettings.gyroSensitivity, currentSettings.gyroProfileVersion) {
        mutableIntStateOf(if (currentSettings.gyroProfileVersion < 1) currentSettings.gyroSensitivity else currentSettings.gyroSensitivityY)
    }
    var gyroAimSensitivityX by remember(currentSettings.gyroAimSensitivityX) { mutableIntStateOf(currentSettings.gyroAimSensitivityX) }
    var gyroAimSensitivityY by remember(currentSettings.gyroAimSensitivityY) { mutableIntStateOf(currentSettings.gyroAimSensitivityY) }
    var gyroCustomSensitivityX by remember(currentSettings.gyroCustomSensitivityX) { mutableIntStateOf(currentSettings.gyroCustomSensitivityX) }
    var gyroCustomSensitivityY by remember(currentSettings.gyroCustomSensitivityY) { mutableIntStateOf(currentSettings.gyroCustomSensitivityY) }
    var gyroDeadZone by remember(currentSettings.gyroDeadZone) { mutableIntStateOf(currentSettings.gyroDeadZone) }
    var controlOpacity''',
    "gyro settings state"
)
settings = once(
    settings,
    '''            gyroSmoothing = gyroSmoothing,
            controlOpacityPercent = controlOpacity,''',
    '''            gyroSmoothing = gyroSmoothing,
            gyroActivationMode = gyroActivationMode,
            gyroProfileVersion = 1,
            gyroSensitivityX = gyroSensitivityX,
            gyroSensitivityY = gyroSensitivityY,
            gyroAimSensitivityX = gyroAimSensitivityX,
            gyroAimSensitivityY = gyroAimSensitivityY,
            gyroCustomSensitivityX = gyroCustomSensitivityX,
            gyroCustomSensitivityY = gyroCustomSensitivityY,
            gyroDeadZone = gyroDeadZone,
            controlOpacityPercent = controlOpacity,''',
    "persist gyro profiles"
)
old_gyro_ui = '''                            SettingsGroup("Gyro") {
                            SettingSwitchRow(
                                title = "Kamera dengan gyro",
                                desc = if (gyroKind == GyroLook.Kind.NONE) {
                                    "HP ini tidak punya sensor gyro atau sensor gerak yang bisa dipakai, jadi fitur ini tidak tersedia."
                                } else {
                                    "Putar kamera dengan menggerakkan HP. Hanya aktif saat bermain, bukan di menu. Bisa juga dinyalakan dari menu dalam game."
                                },
                                checked = gyroEnabled && gyroKind != GyroLook.Kind.NONE,
                                onCheckedChange = {
                                    if (gyroKind != GyroLook.Kind.NONE) {
                                        gyroEnabled = it
                                        commitSettings()
                                    }
                                }
                            )
                            if (gyroKind != GyroLook.Kind.NONE) {
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Sensitivitas gyro",
                                    desc = "Seberapa jauh kamera berputar untuk satu gerakan HP. 100% kira-kira searah 1:1.",
                                    valueText = "$gyroSensitivity%",
                                    value = gyroSensitivity.coerceIn(25, 400).toFloat(),
                                    valueRange = 25f..400f,
                                    steps = 74,
                                    onValueChange = {
                                        gyroSensitivity = it.roundToInt()
                                        commitSettings()
                                    }
                                )
                                SettingDivider()
                                val shownSmoothing = GyroLook.effectiveSmoothing(gyroSmoothing, gyroKind)
                                SettingSliderRow(
                                    title = "Kehalusan gyro",
                                    desc = if (gyroKind == GyroLook.Kind.HARDWARE) {
                                        "Meredam goyangan kecil. Makin tinggi makin halus tapi sedikit lebih lambat. Bawaan otomatis: mati untuk gyro asli."
                                    } else {
                                        "Meredam goyangan kecil. Makin tinggi makin halus tapi sedikit lebih lambat. HP ini memakai gyro software (dihitung dari sensor lain), jadi bawaannya dibuat lebih halus."
                                    },
                                    valueText = "$shownSmoothing%",
                                    value = shownSmoothing.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = {
                                        gyroSmoothing = it.roundToInt()
                                        commitSettings()
                                    }
                                )
                                SettingDivider()
                                SettingSwitchRow(
                                    title = "Balik atas-bawah",
                                    desc = "Condongkan HP ke atas untuk melihat ke bawah.",
                                    checked = gyroInvertY,
                                    onCheckedChange = {
                                        gyroInvertY = it
                                        commitSettings()
                                    }
                                )
                            }
                            }
'''
new_gyro_ui = '''                            SettingsGroup("Gyro") {
                                SettingSwitchRow(
                                    title = "Камера с гироскопом",
                                    desc = if (gyroKind == GyroLook.Kind.NONE) {
                                        "На устройстве нет доступного датчика движения."
                                    } else {
                                        "Управление камерой Minecraft движением телефона."
                                    },
                                    checked = gyroEnabled && gyroKind != GyroLook.Kind.NONE,
                                    onCheckedChange = {
                                        if (gyroKind != GyroLook.Kind.NONE) {
                                            gyroEnabled = it
                                            commitSettings()
                                        }
                                    }
                                )
                                if (gyroKind != GyroLook.Kind.NONE) {
                                    SettingDivider()
                                    SettingSwitchRow(
                                        title = "Всегда активен",
                                        desc = "Гироскоп работает всё время, пока Minecraft захватил камеру.",
                                        checked = gyroActivationMode == "ALWAYS",
                                        onCheckedChange = { if (it) { gyroActivationMode = "ALWAYS"; commitSettings() } }
                                    )
                                    SettingDivider()
                                    SettingSwitchRow(
                                        title = "При прицеливании",
                                        desc = "Гироскоп включается только при удержании правой кнопки мыши или кнопки использования.",
                                        checked = gyroActivationMode == "AIM",
                                        onCheckedChange = { if (it) { gyroActivationMode = "AIM"; commitSettings() } }
                                    )
                                    SettingDivider()
                                    SettingSwitchRow(
                                        title = "Ручная активация",
                                        desc = "На игровом экране появится отдельная кнопка GYRO для включения и выключения гироскопа.",
                                        checked = gyroActivationMode == "CUSTOM",
                                        onCheckedChange = { if (it) { gyroActivationMode = "CUSTOM"; commitSettings() } }
                                    )
                                    SettingDivider()
                                    val activeSensitivityX = when (gyroActivationMode) {
                                        "AIM" -> gyroAimSensitivityX
                                        "CUSTOM" -> gyroCustomSensitivityX
                                        else -> gyroSensitivityX
                                    }
                                    val activeSensitivityY = when (gyroActivationMode) {
                                        "AIM" -> gyroAimSensitivityY
                                        "CUSTOM" -> gyroCustomSensitivityY
                                        else -> gyroSensitivityY
                                    }
                                    SettingSliderRow(
                                        title = "Чувствительность X",
                                        desc = "Горизонтальное вращение камеры для выбранного режима.",
                                        valueText = activeSensitivityX.toString() + "%",
                                        value = activeSensitivityX.coerceIn(25, 400).toFloat(),
                                        valueRange = 25f..400f,
                                        steps = 74,
                                        onValueChange = { value ->
                                            val next = value.roundToInt()
                                            when (gyroActivationMode) {
                                                "AIM" -> gyroAimSensitivityX = next
                                                "CUSTOM" -> gyroCustomSensitivityX = next
                                                else -> gyroSensitivityX = next
                                            }
                                            commitSettings()
                                        }
                                    )
                                    SettingDivider()
                                    SettingSliderRow(
                                        title = "Чувствительность Y",
                                        desc = "Вертикальное вращение камеры для выбранного режима.",
                                        valueText = activeSensitivityY.toString() + "%",
                                        value = activeSensitivityY.coerceIn(25, 400).toFloat(),
                                        valueRange = 25f..400f,
                                        steps = 74,
                                        onValueChange = { value ->
                                            val next = value.roundToInt()
                                            when (gyroActivationMode) {
                                                "AIM" -> gyroAimSensitivityY = next
                                                "CUSTOM" -> gyroCustomSensitivityY = next
                                                else -> gyroSensitivityY = next
                                            }
                                            commitSettings()
                                        }
                                    )
                                    SettingDivider()
                                    SettingSliderRow(
                                        title = "Мёртвая зона",
                                        desc = "Подавляет дрожание камеры, когда телефон неподвижен.",
                                        valueText = gyroDeadZone.toString(),
                                        value = gyroDeadZone.coerceIn(0, 50).toFloat(),
                                        valueRange = 0f..50f,
                                        steps = 9,
                                        onValueChange = { gyroDeadZone = it.roundToInt(); commitSettings() }
                                    )
                                    SettingDivider()
                                    val shownSmoothing = GyroLook.effectiveSmoothing(gyroSmoothing, gyroKind)
                                    SettingSliderRow(
                                        title = "Сглаживание",
                                        desc = "Чем выше значение, тем плавнее движение, но с небольшой задержкой.",
                                        valueText = shownSmoothing.toString() + "%",
                                        value = shownSmoothing.toFloat(),
                                        valueRange = 0f..100f,
                                        steps = 19,
                                        onValueChange = { gyroSmoothing = it.roundToInt(); commitSettings() }
                                    )
                                    SettingDivider()
                                    SettingSwitchRow(
                                        title = "Инвертировать Y",
                                        desc = "Наклон телефона вверх перемещает камеру вниз.",
                                        checked = gyroInvertY,
                                        onCheckedChange = { gyroInvertY = it; commitSettings() }
                                    )
                                    SettingDivider()
                                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                        Button(enabled = gyroKind != GyroLook.Kind.NONE, onClick = {
                                            gyroCalibrationController.start()
                                            gyroCalibrationController.calibrate(stopAfter = true)
                                        }) {
                                            Text("Калибровать")
                                        }
                                        OutlinedButton(enabled = gyroKind != GyroLook.Kind.NONE, onClick = {
                                            gyroCalibrationController.resetCalibration()
                                        }) {
                                            Text("Сброс калибровки")
                                        }
                                    }
                                }
                            }
'''
gyro_match = re.search(r'(?m)^([ \t]*)(?:BL)?SettingsGroup\("Gyro"\)\s*\{', settings)
if not gyro_match:
    gyro_lines = [f"{index + 1}: {line}" for index, line in enumerate(settings.splitlines()) if "gyro" in line.lower()]
    raise SystemExit("Could not locate Gyro settings group. Actual gyro lines: " + repr(gyro_lines[:80]))
gyro_open = settings.find("{", gyro_match.start())
gyro_depth = 0
gyro_end = -1
for index in range(gyro_open, len(settings)):
    if settings[index] == "{":
        gyro_depth += 1
    elif settings[index] == "}":
        gyro_depth -= 1
        if gyro_depth == 0:
            gyro_end = index
            break
if gyro_end < 0:
    raise SystemExit("Unclosed SettingsGroup(Gyro) block in SettingsScreen.kt.")
group_decl = gyro_match.group(0).strip().rstrip("{").rstrip()
new_gyro_ui = new_gyro_ui.replace('SettingsGroup("Gyro")', group_decl)
if new_gyro_ui.count("{") != new_gyro_ui.count("}"):
    raise SystemExit("Generated gyro settings block has unbalanced braces.")
settings = settings[:gyro_match.start()] + new_gyro_ui.rstrip("\n") + settings[gyro_end + 1:]
write("ui/screens/SettingsScreen.kt", settings)

# 6) Surface a manual activation button only when CUSTOM mode is selected.
activity = read("GameActivity.kt")
activity = once(
    activity,
    '''    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
''',
    '''    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // Keep Minecraft's SurfaceView at its original size while the Android IME is open.
        // The Smart Chat preview uses the IME inset as an overlay; the game surface itself is not resized or panned.
        window.setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_NOTHING)
''',
    "keep game viewport stable while Android keyboard opens"
)
activity = once(
    activity,
    '''    override fun dispatchGenericMotionEvent(event: MotionEvent): Boolean {
''',
    '''    override fun dispatchGenericMotionEvent(event: MotionEvent): Boolean {
        if (event.isFromSource(InputDevice.SOURCE_MOUSE) || event.isFromSource(InputDevice.SOURCE_MOUSE_RELATIVE)) {
            GyroLook.setAimingPressed((event.buttonState and MotionEvent.BUTTON_SECONDARY) != 0)
        }
''',
    "track physical mouse right-button aim while playing"
)
activity = once(
    activity,
    '''    override fun dispatchTouchEvent(event: MotionEvent): Boolean {
''',
    '''    override fun dispatchTouchEvent(event: MotionEvent): Boolean {
        if (event.isFromSource(InputDevice.SOURCE_MOUSE) || event.isFromSource(InputDevice.SOURCE_MOUSE_RELATIVE)) {
            GyroLook.setAimingPressed((event.buttonState and MotionEvent.BUTTON_SECONDARY) != 0)
        }
''',
    "track physical mouse right-button aim in touch dispatch"
)
activity = once(
    activity,
    '''    val gyroLook = remember {
        GyroLook(context) { ZLBridgeStates.cursorMode.value == CURSOR_DISABLED && !MenuMouse.overlayOpen }
    }
''',
    '''    var gyroCustomActivation by remember { mutableStateOf(false) }
    val gyroLook = remember {
        GyroLook(context) { ZLBridgeStates.cursorMode.value == CURSOR_DISABLED && !MenuMouse.overlayOpen }
    }
    LaunchedEffect(launcherSettings.gyroActivationMode) {
        if (launcherSettings.gyroActivationMode != "CUSTOM") {
            gyroCustomActivation = false
            GyroLook.setCustomActivation(false)
        }
    }
''',
    "manual gyro activation state"
)
activity = once(
    activity,
    '''        // 3. Kursor menu milik launcher. Terlihat di menu untuk jari/controller, dan untuk mouse fisik yang sedang
''',
    '''        if (launcherSettings.gyroEnabled &&
            launcherSettings.gyroActivationMode == "CUSTOM" &&
            !overlayCoversGame &&
            gameCursorMode == CURSOR_DISABLED
        ) {
            val gyroButtonShape = RoundedCornerShape(18.dp)
            Box(
                modifier = Modifier
                    .align(Alignment.TopCenter)
                    .padding(top = 46.dp)
                    .clip(gyroButtonShape)
                    .background(Color(0xE61A1D22))
                    .border(1.dp, Color.White.copy(alpha = 0.28f), gyroButtonShape)
                    .clickable {
                        gyroCustomActivation = !gyroCustomActivation
                        GyroLook.setCustomActivation(gyroCustomActivation)
                    }
                    .padding(horizontal = 16.dp, vertical = 8.dp),
                contentAlignment = Alignment.Center
            ) {
                Text(
                    text = if (gyroCustomActivation) "GYRO: ON" else "GYRO",
                    color = Color.White,
                    fontSize = 12.sp
                )
            }
        }

        // 3. Kursor menu milik launcher. Terlihat di menu untuk jari/controller, dan untuk mouse fisik yang sedang
''',
    "manual gyro activation HUD control"
)
activity = once(
    activity,
    '''            onGyroSensitivityChange = { value ->
                SettingsManager.updateSettings(context, launcherSettings.copy(gyroSensitivity = value))
            },
''',
    '''            onGyroSensitivityChange = { value ->
                SettingsManager.updateSettings(
                    context,
                    launcherSettings.copy(
                        gyroSensitivity = value,
                        gyroProfileVersion = 1,
                        gyroSensitivityX = value,
                        gyroSensitivityY = value
                    )
                )
            },
''',
    "keep in-game gyro slider backward compatible"
)
write("GameActivity.kt", activity)

# 7) Smart Chat: bounded local history, command-aware IME, history navigation and quick insert.
chat = read("core/game/input/TouchCharInput.kt")
chat = add_import(chat, "org.json.JSONArray")
chat = once(
    chat,
    '''    private var mIsDoingInternalChanges = false
    private var mListener: InputListener? = null
''',
    '''    private var mIsDoingInternalChanges = false
    private var mListener: InputListener? = null
    private val smartDraft = StringBuilder()
    private val recentHistory = mutableListOf<String>()
    private var historyPosition = -1
    private var draftBeforeHistory = ""
    private var historyListener: ((List<String>) -> Unit)? = null

    private fun storedHistory(key: String): MutableList<String> {
        return try {
            val raw = context.getSharedPreferences("bl_smart_chat", Context.MODE_PRIVATE).getString(key, "[]")
            val json = JSONArray(raw ?: "[]")
            MutableList(json.length()) { index -> json.optString(index) }.filter { it.isNotBlank() }
                .distinct().take(20).toMutableList()
        } catch (_: Throwable) {
            mutableListOf()
        }
    }

    private fun publishHistory() {
        historyListener?.invoke(recentHistory.toList())
    }

    private fun saveHistoryEntry() {
        val entry = smartDraft.toString()
        if (entry.isBlank()) return
        val commands = storedHistory("commands")
        val messages = storedHistory("messages")
        val selected = if (entry.startsWith("/")) commands else messages
        selected.remove(entry)
        selected.add(0, entry)
        while (selected.size > 20) selected.removeAt(selected.lastIndex)
        val recent = storedHistory("recent")
        recent.remove(entry)
        recent.add(0, entry)
        while (recent.size > 30) recent.removeAt(recent.lastIndex)
        val prefs = context.getSharedPreferences("bl_smart_chat", Context.MODE_PRIVATE)
        prefs.edit()
            .putString(if (entry.startsWith("/")) "commands" else "messages", JSONArray(selected).toString())
            .putString("recent", JSONArray(recent).toString())
            .apply()
        recentHistory.clear()
        recentHistory.addAll(recent)
        publishHistory()
        historyPosition = -1
    }

    fun setHistoryListener(listener: ((List<String>) -> Unit)?) {
        historyListener = listener
        recentHistory.clear()
        recentHistory.addAll(storedHistory("recent"))
        publishHistory()
    }

    /** Replace the current draft by routing backspaces and characters through the normal Minecraft input bridge. */
    fun insertText(value: String, keepHistoryPosition: Boolean = false) {
        val next = value.replace('\\n', ' ').replace('\\r', ' ').take(256)
        val previousLength = smartDraft.length
        repeat(previousLength) { mListener?.onBackspace() }
        smartDraft.setLength(0)
        next.forEach { char ->
            smartDraft.append(char)
            mListener?.onSend(char)
        }
        mIsDoingInternalChanges = true
        setText(TEXT_FILLER + next)
        setSelection(text?.length ?: 0)
        mIsDoingInternalChanges = false
        if (!keepHistoryPosition) historyPosition = -1
        updateCommandInputType()
    }

    fun appendText(value: String) {
        if (value.isNotEmpty()) insertText(smartDraft.toString() + value)
    }

    private fun navigateHistory(direction: Int) {
        if (recentHistory.isEmpty()) return
        if (historyPosition < 0) draftBeforeHistory = smartDraft.toString()
        val next = (historyPosition + direction).coerceIn(-1, recentHistory.lastIndex)
        val value = if (next < 0) draftBeforeHistory else recentHistory[next]
        insertText(value, keepHistoryPosition = true)
        historyPosition = next
    }

    private fun updateCommandInputType() {
        val nextType = if (smartDraft.startsWith("/")) {
            InputType.TYPE_CLASS_TEXT or
                InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD or
                InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS
        } else {
            InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_CAP_SENTENCES
        }
        if (inputType != nextType) {
            val end = selectionEnd
            setRawInputType(nextType)
            setSelection(end.coerceIn(0, text?.length ?: 0))
            post {
                val imm = context.getSystemService(Context.INPUT_METHOD_SERVICE) as? InputMethodManager
                imm?.restartInput(this)
            }
        }
    }
''',
    "Smart Chat state and history"
)
chat = once(
    chat,
    '''        setOnEditorActionListener { _, _, _ ->
            val imm = context.getSystemService(Context.INPUT_METHOD_SERVICE) as? InputMethodManager
            imm?.hideSoftInputFromWindow(windowToken, 0)
            mListener?.onEnter()
            clear()
            false
        }
''',
    '''        setOnEditorActionListener { _, _, _ ->
            saveHistoryEntry()
            val imm = context.getSystemService(Context.INPUT_METHOD_SERVICE) as? InputMethodManager
            imm?.hideSoftInputFromWindow(windowToken, 0)
            mListener?.onEnter()
            clear()
            false
        }
''',
    "save chat history when message is sent"
)
chat = once(
    chat,
    '''    fun clear() {
        mIsDoingInternalChanges = true
        setText(TEXT_FILLER)
        setSelection(TEXT_FILLER.length)
        mIsDoingInternalChanges = false
    }
''',
    '''    fun clear() {
        smartDraft.setLength(0)
        historyPosition = -1
        mIsDoingInternalChanges = true
        setText(TEXT_FILLER)
        setSelection(TEXT_FILLER.length)
        mIsDoingInternalChanges = false
        updateCommandInputType()
    }

    override fun onKeyDown(keyCode: Int, event: KeyEvent): Boolean {
        if (event.action == KeyEvent.ACTION_DOWN && keyCode == KeyEvent.KEYCODE_DPAD_UP) {
            navigateHistory(1)
            return true
        }
        if (event.action == KeyEvent.ACTION_DOWN && keyCode == KeyEvent.KEYCODE_DPAD_DOWN) {
            navigateHistory(-1)
            return true
        }
        return super.onKeyDown(keyCode, event)
    }
''',
    "chat clear and keyboard history navigation"
)
chat = once(
    chat,
    '''        mListener?.let { listener ->
            for (i in 0 until lengthBefore) {
                listener.onBackspace()
            }
            var count = 0
            var i = start
            while (count < lengthAfter && i < text.length) {
                listener.onSend(text[i])
                count++
                i++
            }
        }

        if (text.isEmpty()) {
            clear()
        }
''',
    '''        mListener?.let { listener ->
            repeat(lengthBefore) {
                if (smartDraft.isNotEmpty()) smartDraft.deleteCharAt(smartDraft.lastIndex)
                listener.onBackspace()
            }
            var count = 0
            var i = start
            while (count < lengthAfter && i < text.length) {
                val char = text[i]
                smartDraft.append(char)
                listener.onSend(char)
                count++
                i++
            }
        }
        historyPosition = -1
        updateCommandInputType()

        if (text.isEmpty()) {
            clear()
        }
''',
    "track Smart Chat draft and command prefix"
)
chat = once(
    chat,
    '''                inputType = InputType.TYPE_CLASS_TEXT or
                        InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD or
                        InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS
''',
    '''                // Normal chat permits autocorrect; slash commands switch it off dynamically.
                inputType = InputType.TYPE_CLASS_TEXT or
                    InputType.TYPE_TEXT_FLAG_CAP_SENTENCES or
                    InputType.TYPE_TEXT_FLAG_AUTO_CORRECT
''',
    "enable autocorrect only for normal chat"
)
chat = once(
    chat,
    '''            }.also { view0 ->
                view = view0.also {
''',
    '''            }.also { view0 ->
                view0.setHistoryListener(mirror::updateHistory)
                mirror.setQuickInsertAction { value -> view0.insertText(value) }
                mirror.setQuickAppendAction { value -> view0.appendText(value) }
                view = view0.also {
''',
    "connect Smart Chat toolbar to native input"
)
chat = once(
    chat,
    '''            mirror.clear()
            view?.disableKeyboard()
            keyboardController?.hide()
''',
    '''            mirror.clear()
            mirror.setQuickInsertAction(null)
            mirror.setQuickAppendAction(null)
            view?.setHistoryListener(null)
            view?.disableKeyboard()
            keyboardController?.hide()
''',
    "release Smart Chat callbacks"
)
write("core/game/input/TouchCharInput.kt", chat)

# 8) Add history and quick-insert actions to the existing keyboard preview overlay.
preview = read("core/game/input/TypingPreview.kt")
preview = add_import(preview, "androidx.compose.foundation.clickable")
preview = add_import(preview, "androidx.compose.foundation.horizontalScroll")
preview = add_import(preview, "androidx.compose.foundation.layout.Arrangement")
preview = add_import(preview, "androidx.compose.foundation.layout.Column")
preview = add_import(preview, "androidx.compose.foundation.layout.Row")
preview = add_import(preview, "androidx.compose.foundation.layout.Spacer")
preview = add_import(preview, "androidx.compose.foundation.layout.height")
preview = add_import(preview, "androidx.compose.foundation.rememberScrollState")
preview = add_import(preview, "androidx.compose.ui.platform.LocalClipboardManager")
preview = once(
    preview,
    '''    var shown by mutableStateOf("")
        private set

    fun append(c: Char) {
''',
    '''    var shown by mutableStateOf("")
        private set
    var historyItems by mutableStateOf<List<String>>(emptyList())
        private set
    private var quickInsertAction: ((String) -> Unit)? = null
    private var quickAppendAction: ((String) -> Unit)? = null

    fun updateHistory(items: List<String>) {
        historyItems = items.take(8)
    }

    fun setQuickInsertAction(action: ((String) -> Unit)?) {
        quickInsertAction = action
    }

    fun quickInsert(value: String) {
        if (value.isNotEmpty()) quickInsertAction?.invoke(value)
    }

    fun setQuickAppendAction(action: ((String) -> Unit)?) {
        quickAppendAction = action
    }

    fun quickAppend(value: String) {
        if (value.isNotEmpty()) quickAppendAction?.invoke(value)
    }

    fun append(c: Char) {
''',
    "Smart Chat preview state"
)
preview = once(
    preview,
    '''@Composable
fun TypingPreviewBar(mirror: TypingMirror) {
    if (!WindowInsets.isImeVisible) return
    Box(
        modifier = Modifier
            .fillMaxSize()
            .imePadding()
            .padding(horizontal = 24.dp, vertical = 4.dp),
        contentAlignment = Alignment.BottomCenter
    ) {
        val typed = mirror.shown
        // material3.Text langsung (bukan pembungkus terjemahan): yang diketik pemain tidak boleh diterjemahkan.
        androidx.compose.material3.Text(
            text = if (typed.isEmpty()) Tr.t(HINT) else typed,
            color = if (typed.isEmpty()) Color(0xFF9AA0A6) else Color.White,
            fontSize = 15.sp,
            maxLines = 2,
            overflow = TextOverflow.Ellipsis,
            modifier = Modifier
                .widthIn(max = 560.dp)
                .fillMaxWidth()
                .background(Color(0xE6101418), RoundedCornerShape(8.dp))
                .padding(horizontal = 12.dp, vertical = 6.dp)
        )
    }
}
''',
    '''@Composable
fun TypingPreviewBar(mirror: TypingMirror) {
    if (!WindowInsets.isImeVisible) return
    val clipboard = LocalClipboardManager.current
    Column(
        modifier = Modifier
            .fillMaxSize()
            .imePadding()
            .padding(horizontal = 24.dp, vertical = 4.dp),
        verticalArrangement = Arrangement.Bottom
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .horizontalScroll(rememberScrollState()),
            horizontalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            listOf("/help", "/tell ", "/w ").forEach { item ->
                androidx.compose.material3.Text(
                    text = item,
                    color = Color.White,
                    fontSize = 12.sp,
                    modifier = Modifier
                        .background(Color(0xE62B323B), RoundedCornerShape(8.dp))
                        .clickable { mirror.quickInsert(item) }
                        .padding(horizontal = 10.dp, vertical = 6.dp)
                )
            }
            mirror.historyItems.take(5).forEach { item ->
                androidx.compose.material3.Text(
                    text = item,
                    color = Color(0xFFE0E5EA),
                    fontSize = 12.sp,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier
                        .background(Color(0xE61B222A), RoundedCornerShape(8.dp))
                        .clickable { mirror.quickInsert(item) }
                        .padding(horizontal = 10.dp, vertical = 6.dp)
                )
            }
            val clipboardText = clipboard.getText()?.text.orEmpty()
            if (clipboardText.isNotEmpty()) {
                androidx.compose.material3.Text(
                    text = "Вставить",
                    color = Color(0xFFE0E5EA),
                    fontSize = 12.sp,
                    modifier = Modifier
                        .background(Color(0xE62B323B), RoundedCornerShape(8.dp))
                        .clickable { mirror.quickAppend(clipboardText) }
                        .padding(horizontal = 10.dp, vertical = 6.dp)
                )
            }
        }
        Spacer(modifier = Modifier.height(5.dp))
        val typed = mirror.shown
        // Preview is an overlay above the IME; it does not resize or recompose the game surface.
        androidx.compose.material3.Text(
            text = if (typed.isEmpty()) Tr.t(HINT) else typed,
            color = if (typed.isEmpty()) Color(0xFF9AA0A6) else Color.White,
            fontSize = 15.sp,
            maxLines = 2,
            overflow = TextOverflow.Ellipsis,
            modifier = Modifier
                .widthIn(max = 560.dp)
                .fillMaxWidth()
                .background(Color(0xE6101418), RoundedCornerShape(8.dp))
                .padding(horizontal = 12.dp, vertical = 6.dp)
        )
    }
}
''',
    "replace preview with Smart Chat quick actions"
)
write("core/game/input/TypingPreview.kt", preview)

# 9) Validate that all key paths are patched and prevent silent partial application.
checks = {
    "core/controls/GyroLook.kt": [
        "gyroAimSensitivityX", "gyroCustomSensitivityY", "calibrationSamplesRemaining",
        "GyroLook", "s.gyroDeadZone", "aimingPressed", "customActivated"
    ],
    "core/game/input/TouchCharInput.kt": [
        "saveHistoryEntry()", "KEYCODE_DPAD_UP", "updateCommandInputType()",
        "setQuickInsertAction", "smartDraft.startsWith"
    ],
    "core/game/input/TypingPreview.kt": [
        "historyItems.take(5)", "mirror.quickInsert", "LocalClipboardManager"
    ],
    "ui/screens/SettingsScreen.kt": [
        "Ручная активация", "Чувствительность X", "Чувствительность Y",
        "Мёртвая зона", "Калибровать", "gyroAimSensitivityX"
    ],
    "GameActivity.kt": ["GYRO: ON", "setCustomActivation", "gyroSensitivityX = value"],
}
for rel, needles in checks.items():
    text = read(rel)
    missing = [needle for needle in needles if needle not in text]
    if missing:
        raise SystemExit(rel + ": required feature checks failed: " + ", ".join(missing))

print("BOUNTY CLIENT 1.0.54 gyro profiles and Smart Chat patch applied and validated.")
