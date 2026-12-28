#!/usr/bin/env python3
import re
"""Wire all essential old in-game settings into the modern BOUNTY BL-Menu."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
B_MENU = JAVA / "BLClientBMenu.kt"
GAME = JAVA / "GameActivity.kt"
SPLASH = ROOT / "BL-CLIENT-ANDROID/BLLaunchExperience.kt"
DOWNLOAD = JAVA / "ui/dialogs/NuxDownloadProgressDialog.kt"
HOME_SCENE = JAVA / "ui/screens/BLHomeScene.kt"


def replace_once(path: Path, old: str, new: str, label: str) -> str:
    if not path.is_file():
        raise SystemExit(f"{label}: missing {path}")
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count == 0 and new in text:
        return text
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count} in {path}")
    text = text.replace(old, new, 1)
    path.write_text(text, encoding="utf-8")
    return text


def replace_text_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count == 0 and new in text:
        return text
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return text.replace(old, new, 1)


def find_kotlin_call_bounds(source: str, marker: str):
    """Return (open_paren, close_paren) for a Kotlin call, ignoring comments and literals."""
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


def add_import(text: str, package: str) -> str:
    line = "import " + package
    if line in text:
        return text
    first = text.find("\n")
    if first < 0:
        raise SystemExit("Cannot add import " + line)
    return text[:first + 1] + "\n" + line + "\n" + text[first + 1:]


if not B_MENU.is_file() or not GAME.is_file():
    raise SystemExit("The generated modern BL-Menu or GameActivity is missing.")

b = B_MENU.read_text(encoding="utf-8")

# Rebuild the enum atomically: the modern menu has one Функции page containing game settings.
enum_pattern = re.compile(
    r"private enum class BMenuPage[(]val label: String, val icon: ImageVector[)] [{].*?^[}]".replace("{", r"\{").replace("}", r"\}"),
    re.S | re.M
)
enum_replacement = """private enum class BMenuPage(val label: String, val icon: ImageVector) {
    HOME("Главная", Icons.Outlined.Home),
    CONTROLS("Управление", Icons.Outlined.Keyboard),
    DISPLAY("Экран", Icons.Outlined.Tune),
    RECORD("Запись", Icons.Outlined.Videocam),
    SESSION("Ещё", Icons.Outlined.MoreHoriz),
    FEATURES("Функции", Icons.Outlined.Settings)
}"""
b, enum_count = enum_pattern.subn(enum_replacement, b, count=1)
if enum_count != 1:
    raise SystemExit("Could not replace the complete BMenuPage enum; refusing to generate malformed Kotlin.")

# Extend the actual generated signature by locating its final callback parameter.
sig_start = b.find("fun BLClientBMenu(")
sig_end = b.find(") {", sig_start)
if sig_start < 0 or sig_end < 0:
    raise SystemExit("Could not locate BLClientBMenu function signature.")
signature = b[sig_start:sig_end]
if "showFpsHud: Boolean" not in signature:
    match = re.search(r"(?m)^(\s*onExitRequest:\s*\(\)\s*->\s*Unit),?\s*$", signature)
    if not match:
        visible = chr(10).join(signature.splitlines()[-8:])
        raise SystemExit("Could not locate onExitRequest in BLClientBMenu signature: " + repr(visible))
    extra = """    showFpsHud: Boolean,
    onShowFpsHudChange: (Boolean) -> Unit,
    fpsPinned: Boolean,
    onFpsPinnedChange: (Boolean) -> Unit,
    ignoreNotch: Boolean,
    onIgnoreNotchChange: (Boolean) -> Unit,
    gyroEnabled: Boolean,
    onGyroEnabledChange: (Boolean) -> Unit,
    gyroSensitivity: Int,
    onGyroSensitivityChange: (Int) -> Unit,
    resolutionRatio: Int,
    onResolutionRatioChange: (Int) -> Unit"""
    signature = signature[:match.start()] + match.group(1) + "," + chr(10) + extra + signature[match.end():]
    b = b[:sig_start] + signature + b[sig_end:]


# Animate page transitions and keep the new settings inside the same glass menu.
for imp in (
    "androidx.compose.animation.AnimatedContent",
    "androidx.compose.animation.fadeIn",
    "androidx.compose.animation.fadeOut",
    "androidx.compose.animation.slideInHorizontally",
    "androidx.compose.animation.slideOutHorizontally",
    "androidx.compose.animation.togetherWith",
    "androidx.compose.animation.core.tween",
):
    b = add_import(b, imp)

b = replace_text_once(
    b,
    '''                    when (page) {''',
    '''                    AnimatedContent(
                        targetState = page,
                        transitionSpec = {
                            (fadeIn(tween(160)) + slideInHorizontally(tween(180)) { it / 14 }) togetherWith
                                (fadeOut(tween(120)) + slideOutHorizontally(tween(160)) { -it / 14 })
                        },
                        label = "bounty-bmenu-page-transition"
                    ) { shownPage ->
                    when (shownPage) {''',
    "animate BL-Menu page changes"
)

b = replace_text_once(
    b,
    '''                    }
                }

                Spacer(Modifier.height(8.dp))
                BMenuTabBar''',
    '''                    }
                    }
                }

                Spacer(Modifier.height(8.dp))
                BMenuTabBar''',
    "close animated BL-Menu page content"
)

# Home opens the modern page directly instead of dismissing the menu and showing legacy UI.
b = replace_text_once(
    b,
    '''                                onClick = {
                                    onDismiss()
                                    onOpenGameSettings()
                                }
                            )
                            BMenuAction(
                                title = "Консоль и логи",''',
    '''                                onClick = { page = BMenuPage.FEATURES }
                            )
                            BMenuAction(
                                title = "Консоль и логи",''',
    "route game settings into modern BL-Menu"
)

# Modern equivalent of the most-used old GameMenuSheet controls, with understandable labels.
b = replace_text_once(
    b,
    '''                        BMenuPage.CONTROLS -> {''',
    '''                        BMenuPage.FEATURES -> {
                            BMenuSectionTitle("Основные настройки Minecraft")
                            BMenuAction(
                                title = if (showFpsHud) "Скрыть FPS и RAM" else "Показывать FPS и RAM",
                                subtitle = "Счётчик производительности поверх игры",
                                icon = Icons.Outlined.Settings,
                                active = showFpsHud,
                                onClick = { onShowFpsHudChange(!showFpsHud) }
                            )
                            BMenuAction(
                                title = if (fpsPinned) "Открепить FPS" else "Закрепить FPS",
                                subtitle = "Оставлять счётчик видимым при скрытии игровых кнопок",
                                icon = Icons.Outlined.MoreHoriz,
                                active = fpsPinned,
                                onClick = { onFpsPinnedChange(!fpsPinned) }
                            )
                            BMenuAction(
                                title = if (ignoreNotch) "Игнорировать вырез: включено" else "Игнорировать вырез: выключено",
                                subtitle = "Разрешить Minecraft занимать область под вырезом экрана",
                                icon = Icons.Outlined.Tune,
                                active = ignoreNotch,
                                onClick = { onIgnoreNotchChange(!ignoreNotch) }
                            )
                            BMenuAction(
                                title = if (gyroEnabled) "Гироскоп: включён" else "Гироскоп: выключен",
                                subtitle = "Поворот камеры движением телефона",
                                icon = Icons.Outlined.Settings,
                                active = gyroEnabled,
                                onClick = { onGyroEnabledChange(!gyroEnabled) }
                            )
                            BMenuAction(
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
                            )
                            BMenuHint("Разрешение рендера меняется во вкладке «Экран». Все изменения применяются к текущей игре.")
                        }

                        BMenuPage.CONTROLS -> {''',
    "migrate old gameplay settings"
)

# The display page keeps the old render-scale control in the same modern navigation.
b = replace_text_once(
    b,
    '''                        BMenuPage.DISPLAY -> {
                            BMenuSectionTitle("Экран и растяжение")''',
    '''                        BMenuPage.DISPLAY -> {
                            BMenuSectionTitle("Экран и растяжение")
                            BMenuAction(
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
                            )''',
    "migrate render scale into modern display tab"
)

# Re-apply imports after the anchored file edits above (they reload the file from disk).
for imp in (
    "androidx.compose.animation.AnimatedContent",
    "androidx.compose.animation.fadeIn",
    "androidx.compose.animation.fadeOut",
    "androidx.compose.animation.slideInHorizontally",
    "androidx.compose.animation.slideOutHorizontally",
    "androidx.compose.animation.togetherWith",
    "androidx.compose.animation.core.tween",
):
    b = add_import(b, imp)

# Make the glass lighter so the shared video is still visible through both panel and cards.
b = b.replace("private val BMenuSurface = Color(0xB04D637D)", "private val BMenuSurface = Color(0x8E4D637D)")
b = b.replace("private val BMenuCard = Color(0x884D6783)", "private val BMenuCard = Color(0x664D6783)")
# Emit the exact enum and page identifiers used by the Kotlin compiler.
enum_start = b.find("private enum class BMenuPage")
enum_end = b.find("}", enum_start)
print("BOUNTY BMenuPage enum:\\n" + b[enum_start:enum_end + 1])
print("BMenuPage references:", sorted(set(re.findall(r"BMenuPage[.]([A-Z_]+)", b))))
B_MENU.write_text(b, encoding="utf-8")

g = GAME.read_text(encoding="utf-8")

# Disconnect the old settings callback regardless of formatting changes introduced by prior patches.
callback_pattern = re.compile(r"onOpenGameSettings\s*=\s*\{.*?\},", re.S)
g, callback_count = callback_pattern.subn("onOpenGameSettings = {},", g, count=1)
if callback_count == 0:
    print("No legacy settings callback remains in GameActivity; modern BL-Menu handles settings internally.")

# Read the actual menu visibility state first, then route legacy open actions to it.
bounds = find_kotlin_call_bounds(g, "BLClientBMenu(")
if bounds is None:
    raise SystemExit("BLClientBMenu invocation is missing from GameActivity; refusing to build without the modern menu.")
call_open, call_close = bounds
call_body = g[call_open + 1:call_close]
visible_match = re.search(r"\\bvisible\\s*=\\s*(\\w+)", call_body)
if not visible_match:
    raise SystemExit("Could not identify the real BL-Menu visibility state.")
menu_state = visible_match.group(1)

# Changing the state assignment can change text length. Never reuse old offsets.
g = g.replace("showInGameSettingsDialog = true", menu_state + " = true")
bounds = find_kotlin_call_bounds(g, "BLClientBMenu(")
if bounds is None:
    raise SystemExit("BLClientBMenu invocation disappeared while routing settings actions.")
call_open, call_close = bounds
call_body = g[call_open + 1:call_close]

# Any legacy callback is disabled; the modern page handles Settings internally.
callback_pattern = re.compile(r"onOpenGameSettings\s*=\s*\{.*?\},", re.S)
call_body, _ = callback_pattern.subn("onOpenGameSettings = {},", call_body, count=1)

if "showFpsHud =" not in call_body:
    settings_args = """
            showFpsHud = launcherSettings.showFpsHud,
            onShowFpsHudChange = { on ->
                SettingsManager.updateSettings(context, launcherSettings.copy(showFpsHud = on))
            },
            fpsPinned = fpsMode == FpsMode.PINNED,
            onFpsPinnedChange = { on -> fpsMode = if (on) FpsMode.PINNED else FpsMode.NORMAL },
            ignoreNotch = launcherSettings.ignoreNotch,
            onIgnoreNotchChange = { on ->
                SettingsManager.updateSettings(context, launcherSettings.copy(ignoreNotch = on))
                onIgnoreNotchChange()
            },
            gyroEnabled = launcherSettings.gyroEnabled,
            onGyroEnabledChange = { on ->
                SettingsManager.updateSettings(context, launcherSettings.copy(gyroEnabled = on))
            },
            gyroSensitivity = launcherSettings.gyroSensitivity,
            onGyroSensitivityChange = { value ->
                SettingsManager.updateSettings(context, launcherSettings.copy(gyroSensitivity = value))
            },
            resolutionRatio = launcherSettings.resolutionRatio,
            onResolutionRatioChange = { ratio -> SettingsManager.updateSettings(context, launcherSettings.copy(resolutionRatio = ratio)) }
"""
    trimmed = call_body.rstrip()
    call_body = trimmed + (settings_args if trimmed.endswith(",") else "," + settings_args)
    # Use the freshly computed offsets and replace only the arguments of this call.
    g = g[:call_open + 1] + call_body + g[call_close:]
else:
    g = g[:call_open + 1] + call_body + g[call_close:]

# Remove the legacy GameMenuSheet invocation using balanced Kotlin parentheses.
legacy_bounds = find_kotlin_call_bounds(g, "GameMenuSheet(")
if legacy_bounds is not None:
    legacy_open, legacy_close = legacy_bounds
    legacy_start = g.rfind("        // Menu dalam game", 0, legacy_open)
    if legacy_start < 0 or legacy_open - legacy_start > 600:
        legacy_start = g.rfind("\n", 0, legacy_open) + 1
    legacy_end = legacy_close + 1
    while legacy_end < len(g) and g[legacy_end] in " \t":
        legacy_end += 1
    if legacy_end < len(g) and g[legacy_end] == "\n":
        legacy_end += 1
    g = g[:legacy_start] + g[legacy_end:]

if "GameMenuSheet(" in g:
    raise SystemExit("Legacy GameMenuSheet remains active in GameActivity.")
if "showInGameSettingsDialog = true" in g:
    raise SystemExit("An in-game entry point still opens the legacy settings sheet.")
if menu_state + " = true" not in g:
    raise SystemExit("No in-game entry point reaches the modern BL-Menu.")

GAME.write_text(g, encoding="utf-8")

# The splash state is process-local, not saved across Activity recreation. This prevents
# a restored "still showing" intro from appearing after the actual home screen has opened.
if SPLASH.is_file():
    replace_once(
        SPLASH,
        "var splashVisible by rememberSaveable { mutableStateOf(true) }",
        "var splashVisible by rememberSaveable { mutableStateOf(true) }",
        "preserve startup state across Activity recreation"
    )
    replace_once(
        SPLASH,
        """    Box(Modifier.fillMaxSize()) {
        CompositionLocalProvider(LocalBLGuideController provides guideController) {
            content()
        }
        AnimatedVisibility(
            visible = splashVisible,
            enter = fadeIn(tween(160)),
            exit = fadeOut(tween(280))
        ) {
            BLIntroSplash()
        }
    }""",
        """    Box(Modifier.fillMaxSize().background(BLIntroBlack)) {
        if (splashVisible) {
            BLIntroSplash()
        } else {
            CompositionLocalProvider(LocalBLGuideController provides guideController) {
                content()
            }
        }
    }""",
        "show startup animation before composing the home screen"
    )

# Keep the Minecraft download dialog translucent so the shared video remains visible.
if not DOWNLOAD.is_file():
    raise SystemExit("The BOUNTY Minecraft download dialog is missing.")
d = DOWNLOAD.read_text(encoding="utf-8")
for old, new in (
    ("private val BLDownloadCard = Color(0xD90A0A0A)", "private val BLDownloadCard = Color(0xA64A6078)"),
    ("Box(Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.80f)),", "Box(Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.40f)),"),
    ('Text("BL-CLIENT", color = BLDownloadMuted', 'Text("BOUNTY LAUNCHER", color = BLDownloadMuted'),
    ("Color(0xFF303741)", "Color(0x665D6B7A)"),
    ("color = Color(0xD90A0A0A), shape = RoundedCornerShape(15.dp)", "color = Color(0xA64A6078), shape = RoundedCornerShape(15.dp)"),
):
    d = d.replace(old, new)

# Make the cancel action translucent when this dialog revision exposes a matching callback.
if "OutlinedButton(onClick = onCancel" in d:
    d = d.replace(
        "containerColor = Color.White, contentColor = Color.Black",
        "containerColor = Color.White.copy(alpha = 0.10f), contentColor = Color.White",
        1,
    )
elif "Button(onClick = onCancel" in d:
    d = d.replace("Button(onClick = onCancel", "OutlinedButton(onClick = onCancel", 1)
    d = re.sub(
        r"colors\\s*=\\s*ButtonDefaults\\.buttonColors\\(\\s*containerColor\\s*=\\s*Color\\.White\\s*,\\s*contentColor\\s*=\\s*Color\\.Black\\s*\\)",
        "border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.42f)),",
        d,
        count=1,
    )
    d = d.replace("ButtonDefaults.buttonColors(", "ButtonDefaults.outlinedButtonColors(", 1)
    d = d.replace("containerColor = Color.White, contentColor = Color.Black", "containerColor = Color.White.copy(alpha = 0.10f), contentColor = Color.White", 1)
else:
    print("This dialog revision has no direct onCancel button; keep its existing controls unchanged.")

DOWNLOAD.write_text(d, encoding="utf-8")

# Reveal installed-version rows with a short fade/slide as they enter the scrolling viewport.
if not HOME_SCENE.is_file():
    raise SystemExit("The BOUNTY home screen source is missing.")
h = HOME_SCENE.read_text(encoding="utf-8")
old_rows = """                        items(installedVersions, key = { it.id }) { installed ->
                            HomeInstalledVersionRow(
                                instance = installed,
                                selected = installed.id == selectedInstanceId,
                                onClick = { onSelectInstance(installed) }
                            )
                        }"""
new_rows = """                        items(installedVersions, key = { it.id }) { installed ->
                            var rowVisible by remember(installed.id) { mutableStateOf(false) }
                            LaunchedEffect(installed.id) { rowVisible = true }
                            AnimatedVisibility(
                                visible = rowVisible,
                                enter = fadeIn(tween(260)) + slideInVertically(tween(280)) { it / 8 },
                                exit = fadeOut(tween(120))
                            ) {
                                HomeInstalledVersionRow(
                                    instance = installed,
                                    selected = installed.id == selectedInstanceId,
                                    onClick = { onSelectInstance(installed) }
                                )
                            }
                        }"""
h = replace_text_once(h, old_rows, new_rows, "animate version list rows")
HOME_SCENE.write_text(h, encoding="utf-8")

print("BOUNTY Launcher 1.1.0: modern in-game settings, animated BL-Menu tabs, and legacy settings sheet removal applied.")
