#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0: repair the in-game BL-Menu and restore the real game backdrop."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "third_party/AmberLauncher/app/src/main/java/com/israadev/nuxlauncher"
MENU = JAVA / "BLClientBMenu.kt"
GAME = JAVA / "GameActivity.kt"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"Required source is missing: {path}")
    return path.read_text(encoding="utf-8")


def add_import(source: str, package: str) -> str:
    line = "import " + package
    if line in source:
        return source
    first = source.find("\n")
    if first < 0:
        raise SystemExit("Cannot add import to malformed Kotlin source: " + line)
    return source[:first + 1] + "\n" + line + "\n" + source[first + 1:]


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)


def replace_function(source: str, marker: str, next_marker: str, replacement: str, label: str) -> str:
    start = source.find(marker)
    if start < 0:
        raise SystemExit(f"{label}: function start is missing")
    end = source.find(next_marker, start + len(marker))
    if end < 0:
        raise SystemExit(f"{label}: next function marker is missing")
    return source[:start] + replacement.rstrip() + "\n\n" + source[end:]


def find_kotlin_call_bounds(source: str, marker: str):
    """Find a Kotlin call's matching parentheses while ignoring comments and literals."""
    start = source.find(marker)
    if start < 0:
        return None
    opening = source.find("(", start + len(marker) - 1)
    if opening < 0:
        return None
    depth = 0
    i = opening
    state = "code"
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
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    return opening, i
        elif state == "string":
            if ch == "\\":
                i += 2
                continue
            if ch == '"':
                state = "code"
        elif state == "raw":
            if source.startswith('"""', i):
                state = "code"
                i += 3
                continue
        elif state == "char":
            if ch == "\\":
                i += 2
                continue
            if ch == "'":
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
    return None


if not MENU.is_file() or not GAME.is_file():
    raise SystemExit("The generated BL-Menu or GameActivity source is missing.")

b = require(MENU)

# The in-game menu must reveal the live Minecraft frame. Never place the launcher
# wallpaper or the Home video on a separate full-screen layer above the game.
launcher_backdrop = """            Image(
                painter = painterResource(com.israadev.nuxlauncher.R.drawable.bounty_background_secondary),
                contentDescription = null,
                contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxSize().blur(14.dp)
            )
            Box(Modifier.fillMaxSize().background(Color(0x28040810)))"""
if launcher_backdrop in b:
    b = b.replace(launcher_backdrop, "            // Transparent root: the live Minecraft frame remains visible behind the glass panel.", 1)
elif "R.drawable.bounty_background_secondary" in b:
    raise SystemExit("Unexpected launcher wallpaper layer remains in BL-Menu; refusing an unsafe partial removal.")

b = b.replace("    val sharedVideoFile = remember { HomeVideo.file(context) }\n", "")
b = b.replace("import com.israadev.nuxlauncher.core.background.HomeVideo\n", "")
b = b.replace("import com.israadev.nuxlauncher.ui.components.HomeVideoLayer\n", "")
if ".blur(" not in b:
    b = b.replace("import androidx.compose.ui.draw.blur\n", "")
if "HomeVideoLayer(" in b or "sharedVideoFile" in b or "R.drawable.bounty_background_secondary" in b:
    raise SystemExit("BL-Menu still creates a non-game backdrop layer.")

# A transparent Dialog window shows Minecraft underneath. Keep only a very light dim
# and a restrained Android 12+ backdrop blur so the stretch preview remains recognizable.
old_window = """        SideEffect {
            val menuWindow = (menuWindowView.parent as? DialogWindowProvider)?.window
            if (menuWindow != null && Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                menuWindow.setBackgroundDrawable(ColorDrawable(android.graphics.Color.TRANSPARENT))
                val attrs = menuWindow.attributes
                val desiredFlags = attrs.flags or WindowManager.LayoutParams.FLAG_BLUR_BEHIND or
                    WindowManager.LayoutParams.FLAG_DIM_BEHIND
                val changed = attrs.flags != desiredFlags ||
                    attrs.blurBehindRadius != 32 || attrs.dimAmount != 0.12f
                attrs.flags = desiredFlags
                attrs.blurBehindRadius = 32
                attrs.dimAmount = 0.12f
                if (changed) menuWindow.attributes = attrs
                menuWindow.setBackgroundBlurRadius(24)
            }
        }"""
new_window = """        SideEffect {
            val menuWindow = (menuWindowView.parent as? DialogWindowProvider)?.window
            if (menuWindow != null) {
                menuWindow.setBackgroundDrawable(ColorDrawable(android.graphics.Color.TRANSPARENT))
                val attrs = menuWindow.attributes
                attrs.flags = attrs.flags or WindowManager.LayoutParams.FLAG_DIM_BEHIND
                attrs.dimAmount = 0.06f
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                    attrs.flags = attrs.flags or WindowManager.LayoutParams.FLAG_BLUR_BEHIND
                    attrs.blurBehindRadius = 18
                }
                menuWindow.attributes = attrs
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                    menuWindow.setBackgroundBlurRadius(16)
                }
            }
        }"""
b = replace_once(b, old_window, new_window, "transparent game backdrop and restrained native blur")

# Avoid leaving a key-capture callback active after the player closes the menu.
cancel_anchor = """    fun handle(context: Context, event: KeyEvent): Boolean {"""
cancel_method = """    fun cancelCapture() {
        capture = null
        consumedKeyUp = KeyEvent.KEYCODE_UNKNOWN
    }

"""
if "fun cancelCapture()" not in b:
    b = replace_once(b, cancel_anchor, cancel_method + cancel_anchor, "hotkey capture cancellation")
b = b.replace(
    """            if (event.keyCode == KeyEvent.KEYCODE_BACK ||
                event.keyCode == KeyEvent.KEYCODE_POWER ||
                event.keyCode == KeyEvent.KEYCODE_VOLUME_UP ||
                event.keyCode == KeyEvent.KEYCODE_VOLUME_DOWN
            ) return false""",
    """            if (event.keyCode == KeyEvent.KEYCODE_UNKNOWN ||
                KeyEvent.isModifierKey(event.keyCode) ||
                event.keyCode == KeyEvent.KEYCODE_BACK ||
                event.keyCode == KeyEvent.KEYCODE_POWER ||
                event.keyCode == KeyEvent.KEYCODE_VOLUME_UP ||
                event.keyCode == KeyEvent.KEYCODE_VOLUME_DOWN
            ) return false"""
)

# Reset the menu to Home on each open and cancel any unfinished hotkey capture on close.
# Earlier patches may move/rename the preceding context effect, so attach this
# lifecycle observer directly before the visibility guard instead of matching
# the whole surrounding block.
if "LaunchedEffect(visible)" not in b:
    if "var page by remember" not in b or "var waitingForKey by remember" not in b:
        raise SystemExit("BL-Menu lifecycle state is missing; cannot safely reset its page or key capture.")
    lifecycle_block = """    LaunchedEffect(visible) {
        if (visible) page = BMenuPage.HOME
        waitingForKey = false
        if (!visible) BLClientBMenuHotkey.cancelCapture()
    }

"""
    guard = re.search(r"(?m)^\s*if\s*\(!visible\)\s*return\s*$", b)
    if guard:
        b = b[:guard.start()] + lifecycle_block + b[guard.start():]
    elif "if (!visible)" in b and "BLClientBMenuHotkey.cancelCapture()" in b:
        print("BL-Menu already has a migrated visibility cancellation guard.")
    else:
        raise SystemExit("Cannot locate the BL-Menu visibility guard for lifecycle cleanup.")

# A single, reusable glass material gives every action/setting card a real translucent
# gradient, fine reflective rim and depth. The main panel retains its moving reflection.
glass_helper = """private fun Modifier.bMenuGlassSurface(
    shape: RoundedCornerShape,
    selected: Boolean = false
): Modifier {
    val top = if (selected) Color(0x765B91B0) else Color(0x581F3448)
    val bottom = if (selected) Color(0x5934516B) else Color(0x3D101B28)
    return this
        .shadow(if (selected) 13.dp else 8.dp, shape, clip = false)
        .clip(shape)
        .background(Brush.verticalGradient(listOf(top, bottom)), shape)
        .border(
            1.dp,
            Brush.linearGradient(
                listOf(
                    Color.White.copy(alpha = 0.36f),
                    Color(0x667CC7E8),
                    Color.White.copy(alpha = 0.09f)
                )
            ),
            shape
        )
        .drawWithContent {
            drawContent()
            drawRect(
                Brush.linearGradient(
                    colors = listOf(
                        Color.Transparent,
                        Color.White.copy(alpha = 0.045f),
                        Color(0x1C9BDFFF),
                        Color.Transparent
                    ),
                    start = Offset(0f, 0f),
                    end = Offset(size.width, size.height)
                )
            )
            drawLine(
                color = Color.White.copy(alpha = 0.12f),
                start = Offset(12.dp.toPx(), 1.dp.toPx()),
                end = Offset((size.width - 12.dp.toPx()).coerceAtLeast(12.dp.toPx()), 1.dp.toPx()),
                strokeWidth = 1.dp.toPx()
            )
        }
}

"""
if "private fun Modifier.bMenuGlassSurface(" not in b:
    insert_at = b.find("@Composable\nprivate fun BMenuAction(")
    if insert_at < 0:
        raise SystemExit("Cannot find the BMenuAction insertion point for shared Liquid Glass.")
    b = b[:insert_at] + glass_helper + b[insert_at:]

for package in (
    "androidx.compose.foundation.interaction.MutableInteractionSource",
    "androidx.compose.foundation.interaction.collectIsPressedAsState",
    "androidx.compose.foundation.selection.toggleable",
    "androidx.compose.ui.semantics.Role",
    "androidx.compose.ui.draw.scale",
    "androidx.compose.ui.draw.shadow",
    "androidx.compose.ui.draw.drawWithContent",
    "androidx.compose.ui.graphics.Brush",
    "androidx.compose.ui.geometry.Offset",
    "androidx.compose.animation.core.animateFloatAsState",
    "androidx.compose.animation.core.tween",
):
    b = add_import(b, package)

toggle_function = """@Composable
private fun BMenuSettingToggle(
    title: String,
    subtitle: String,
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit
) {
    val shape = RoundedCornerShape(13.dp)
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val scale by animateFloatAsState(
        targetValue = if (pressed) 0.985f else 1f,
        animationSpec = tween(120),
        label = "bmenu-toggle-press"
    )
    Row(
        modifier = Modifier.fillMaxWidth()
            .scale(scale)
            .bMenuGlassSurface(shape, selected = checked)
            .toggleable(
                value = checked,
                role = Role.Switch,
                interactionSource = interaction,
                indication = null,
                onValueChange = onCheckedChange
            )
            .padding(start = 11.dp, end = 7.dp, top = 7.dp, bottom = 7.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Column(
            Modifier.weight(1f).padding(end = 7.dp),
            verticalArrangement = Arrangement.spacedBy(2.dp)
        ) {
            Text(title, color = BMenuText, fontSize = 11.5.sp, fontWeight = FontWeight.SemiBold)
            Text(subtitle, color = BMenuMuted, fontSize = 9.5.sp, lineHeight = 13.sp)
        }
        // The parent row owns the single toggle action; a second Switch callback caused double toggles.
        Switch(checked = checked, onCheckedChange = null)
    }
}"""
slider_function = """@Composable
private fun BMenuSettingSlider(
    title: String,
    subtitle: String,
    value: Int,
    range: IntRange,
    enabled: Boolean = true,
    onValueChange: (Int) -> Unit
) {
    val shape = RoundedCornerShape(13.dp)
    Column(
        modifier = Modifier.fillMaxWidth()
            .bMenuGlassSurface(shape)
            .padding(horizontal = 11.dp, vertical = 8.dp),
        verticalArrangement = Arrangement.spacedBy(3.dp)
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text(title, color = BMenuText, fontSize = 11.5.sp, fontWeight = FontWeight.SemiBold)
                Text(subtitle, color = BMenuMuted, fontSize = 9.5.sp, lineHeight = 13.sp)
            }
            Text(
                if (title == "Размер курсора") "$value dp" else "$value%",
                color = BMenuText,
                fontSize = 10.5.sp,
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
}"""
b = replace_function(
    b,
    "@Composable\nprivate fun BMenuSettingToggle(",
    "@Composable\nprivate fun BMenuSettingSlider(",
    toggle_function,
    "repair the single-action toggle rows"
)
b = replace_function(
    b,
    "@Composable\nprivate fun BMenuSettingSlider(",
    "@Composable\nprivate fun BMenuSectionTitle(",
    slider_function,
    "rebuild the setting slider rows"
)

action_function = """@Composable
private fun BMenuAction(
    title: String,
    subtitle: String,
    icon: ImageVector,
    active: Boolean = false,
    danger: Boolean = false,
    onClick: () -> Unit
) {
    val shape = RoundedCornerShape(13.dp)
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val scale by animateFloatAsState(
        targetValue = if (pressed) 0.985f else 1f,
        animationSpec = tween(120),
        label = "bmenu-action-press"
    )
    Row(
        modifier = Modifier.fillMaxWidth()
            .scale(scale)
            .bMenuGlassSurface(shape, selected = active)
            .clickable(interactionSource = interaction, indication = null, onClick = onClick)
            .padding(horizontal = 10.dp, vertical = 9.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Box(
            modifier = Modifier.size(31.dp).clip(RoundedCornerShape(9.dp))
                .background(Color.White.copy(alpha = 0.07f)),
            contentAlignment = Alignment.Center
        ) {
            Icon(
                imageVector = icon,
                contentDescription = null,
                tint = if (danger) Color(0xFFFFB1B1) else BMenuText,
                modifier = Modifier.size(16.dp)
            )
        }
        Spacer(Modifier.width(9.dp))
        Column(modifier = Modifier.weight(1f)) {
            Text(
                title,
                color = if (danger) Color(0xFFFFB1B1) else BMenuText,
                fontSize = 12.5.sp,
                fontWeight = FontWeight.SemiBold,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )
            Text(
                subtitle,
                color = BMenuMuted,
                fontSize = 9.5.sp,
                lineHeight = 13.sp,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis
            )
        }
    }
}"""
b = replace_function(
    b,
    "@Composable\nprivate fun BMenuAction(",
    "@Composable\nprivate fun BMenuTabBar(",
    action_function,
    "rebuild clickable Liquid Glass action cards"
)

# The bottom navigation is another nested glass surface, not an opaque strip.
b = b.replace(
    """        modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp))
            .background(BMenuCard).padding(4.dp),""",
    """        modifier = Modifier.fillMaxWidth()
            .bMenuGlassSurface(RoundedCornerShape(16.dp))
            .padding(4.dp),"""
)

# Use the actual Minecraft resolution callback. Writing only SettingsManager left the
# saved percentage changed while the live Surface/TextureView kept the old buffer size.
old_ratio_action = """                            BMenuAction(
                                title = "Разрешение рендера: $resolutionRatio%",
                                subtitle = "Нажми, чтобы переключить 50%, 75%, 100% и 125%",
                                icon = Icons.Outlined.Tune,
                                onClick = {
                                    onResolutionRatioChange(
                                        when (resolutionRatio) {
                                            in Int.MIN_VALUE..59 -> 75
                                            in 60..89 -> 100
                                            in 90..112 -> 125
                                            else -> 50
                                        }
                                    )
                                }
                            )"""
new_ratio_slider = """                            BMenuSettingSlider(
                                title = "Разрешение рендера",
                                subtitle = "Масштаб текущего игрового изображения · 40–125%",
                                value = settings.resolutionRatio.coerceIn(40, 125),
                                range = 40..125,
                                enabled = !settings.customResolution
                            ) { newValue ->
                                onResolutionRatioChange(newValue)
                            }"""
if old_ratio_action in b:
    b = replace_once(b, old_ratio_action, new_ratio_slider, "replace the non-live resolution cycle with a real slider")
else:
    display_start = b.find("BMenuPage.DISPLAY -> {")
    display_end = b.find("BMenuPage.RECORD -> {", display_start)
    display_block = b[display_start:display_end] if display_start >= 0 and display_end > display_start else ""
    if "Разрешение рендера" in display_block and "onResolutionRatioChange" in display_block:
        print("BL-Menu already contains a migrated render-resolution control; preserving its callback.")
    else:
        display_anchor = 'BMenuSectionTitle("Экран и растяжение")'
        if display_anchor not in b:
            raise SystemExit("Cannot find the BL-Menu display section for a render-resolution slider.")
        b = replace_once(
            b,
            display_anchor,
            display_anchor + "\\n" + new_ratio_slider,
            "insert migrated render-resolution slider"
        )

# The original gyro sensitivity was a five-step cycle. Restore its full 25–400% range.
old_gyro_action = """                            BMenuAction(
                                title = "Чувствительность гироскопа: $gyroSensitivity%",
                                subtitle = "Нажми, чтобы изменить значение",
                                icon = Icons.Outlined.Tune,
                                onClick = {
                                    onGyroSensitivityChange(
                                        when {
                                            gyroSensitivity < 75 -> 100
                                            gyroSensitivity < 125 -> 150
                                            gyroSensitivity < 175 -> 200
                                            gyroSensitivity < 225 -> 250
                                            else -> 50
                                        }
                                    )
                                }
                            )"""
new_gyro_slider = """                            BMenuSettingSlider(
                                title = "Чувствительность гироскопа",
                                subtitle = "Точность поворота камеры · 25–400%",
                                value = gyroSensitivity.coerceIn(25, 400),
                                range = 25..400
                            ) { newValue ->
                                onGyroSensitivityChange(newValue)
                            }"""
b = replace_once(b, old_gyro_action, new_gyro_slider, "restore the complete gyro sensitivity range")

# Quick shortcuts should act on the game, not leave the menu covering the opened chat/inventory.
for key in (
    "GLFW_KEY_ESCAPE", "GLFW_KEY_T", "GLFW_KEY_SLASH", "GLFW_KEY_TAB",
    "GLFW_KEY_E", "GLFW_KEY_F1", "GLFW_KEY_F2", "GLFW_KEY_F3", "GLFW_KEY_F5"
):
    old = f"onClick = {{ onSendKeycode(LwjglGlfwKeycode.{key}) }}"
    new = f"onClick = {{ onDismiss(); onSendKeycode(LwjglGlfwKeycode.{key}) }}"
    if old in b:
        b = b.replace(old, new, 1)

# Show whether screen recording is currently active when the Record page is reopened.
b = b.replace(
    """                                title = "Начать / остановить запись",
                                subtitle = "Записать игровой экран Minecraft",""",
    """                                title = if (ScreenRecorder.isRecording) "Остановить запись" else "Начать запись",
                                subtitle = if (ScreenRecorder.isRecording) "Запись экрана сейчас активна" else "Записать игровой экран Minecraft",""",
    1
)

# Final static checks for all functions that must survive from the 1.0.53 menu.
# Stretch persistence now flows through onStretchMinecraftChange to GameActivity / SettingsManager; the legacy BLStretchPrefs.save helper is no longer part of the menu API.
for required in (
    "Назначить клавишу меню",
    "Быстрые клавиши Minecraft",
    "Открыть клавиатуру",
    "Редактор кнопок",
    "Отключить растяг",
    "Включить растяг",
    "stretchEnabled",
    "onStretchEnabledChange",
    "Разрешение рендера",
    "Настройки игры",
    "Консоль и логи",
    "Записывать микрофон",
    "Защита от перегрева",
    "settings.cursorSensitivity",
    "settings.captureSensitivity",
    "settings.physicalMouseCursorSpeed",
    "settings.physicalMouseCameraSpeed",
    "settings.recordQuality",
    "settings.recordFps",
    "settings.recordMic",
    "settings.recordThermalGuard",
    "gyroSmoothing",
    "onSendKeycode",
    "onOpenCustomGui",
    "onRequestKeyboard",
    "onToggleControls",
    "ScreenRecorder.hold(ScreenRecorder.Hold.MENU)",
    "bMenuGlassSurface(",
    "toggleable(",
    "Switch(checked = checked, onCheckedChange = null)",
):
    if required not in b:
        raise SystemExit("A required old BL-Menu function or Liquid Glass repair is missing: " + required)
if "HomeVideoLayer(" in b or "R.drawable.bounty_background_secondary" in b:
    raise SystemExit("The BL-Menu must not cover Minecraft with the app background.")

MENU.write_text(b, encoding="utf-8")

# Repair the GameActivity integration: menu visibility must suspend game mouse capture,
# and resolution changes must resize the actual in-game rendering surface immediately.
g = require(GAME)
bounds = find_kotlin_call_bounds(g, "BLClientBMenu(")
if bounds is None:
    raise SystemExit("BLClientBMenu call site is missing from GameActivity.")
call_open, call_close = bounds
call_body = g[call_open + 1:call_close]
visible_match = re.search(r"\bvisible\s*=\s*(\w+)", call_body)
if not visible_match:
    raise SystemExit("Cannot identify the BL-Menu visibility state in GameActivity.")
menu_state = visible_match.group(1)

old_live_resolution = "onResolutionRatioChange = { ratio -> SettingsManager.updateSettings(context, launcherSettings.copy(resolutionRatio = ratio)) }"
new_live_resolution = "onResolutionRatioChange = { ratio -> onResolutionChange(ratio) }"
if "onResolutionChange(ratio)" in call_body:
    print("BL-Menu resolution callback already uses the live Minecraft resize path.")
else:
    # Preserve the live surface resize even when an earlier migration changed
    # whitespace or the SettingsManager receiver in the old callback.
    live_callback = re.search(r"onResolutionRatioChange\\s*=\\s*\\{\\s*ratio\\s*->.*?\\}", call_body, re.S)
    if live_callback is None:
        raise SystemExit("Cannot locate the BL-Menu resolution callback in GameActivity.")
    call_body = call_body[:live_callback.start()] + new_live_resolution + call_body[live_callback.end():]
for field, variable in (
    ("showFpsHud", "on"),
    ("ignoreNotch", "on"),
    ("gyroEnabled", "on"),
    ("gyroSensitivity", "value"),
    ("gyroInvertY", "enabled"),
    ("gyroSmoothing", "value"),
):
    call_body = call_body.replace(
        f"SettingsManager.updateSettings(context, launcherSettings.copy({field} = {variable}))",
        f"SettingsManager.updateSettings(context, SettingsManager.settings.value.copy({field} = {variable}))"
    )

g = g[:call_open + 1] + call_body + g[call_close:]

# The active menu must be part of the overlay lock or gameplay mouse/touch can leak through
# the glass panel and controls become intermittently unresponsive.
overlay_match = re.search(r"(?m)^(\s*val overlayCoversGame = )([^\n]+)$", g)
if overlay_match is None:
    raise SystemExit("GameActivity overlayCoversGame state is missing.")
overlay_expr = overlay_match.group(2)
if menu_state not in overlay_expr:
    g = g[:overlay_match.start(2)] + menu_state + " || " + overlay_expr + g[overlay_match.end(2):]
if "MenuMouse.overlayOpen = overlayCoversGame" not in g:
    raise SystemExit("The BL-Menu is not connected to MenuMouse overlay blocking.")
if "LaunchedEffect(overlayCoversGame)" not in g:
    raise SystemExit("Opening BL-Menu does not reset held game mouse/macro inputs.")

# The old quick actions and live rendering path must remain wired in the generated activity.
for required in (
    "onResolutionRatioChange = { ratio -> onResolutionChange(ratio) }",
    "onStretchMinecraftChange",
    "onSendKeycode",
    "onToggleRecord",
    "onOpenCustomGui",
    "onOpenConsoleLog",
):
    if required not in g and required not in call_body:
        raise SystemExit("GameActivity lost a required BL-Menu callback: " + required)

GAME.write_text(g, encoding="utf-8")
print("BOUNTY CLIENT 1.2.0: BL-Menu now reveals the live Minecraft frame, uses translucent Liquid Glass controls, restores the 1.0.53 functions, fixes duplicate toggle handling and applies render-scale changes to the game surface.")
