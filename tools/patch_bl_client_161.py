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

# A dedicated in-menu page replaces the old second GameMenuSheet window.
# Add the in-game settings page while preserving exact generated enum formatting.
if 'GAME("Игра", Icons.Outlined.Settings)' not in b:
    session_at = b.find("SESSION(")
    if session_at < 0:
        candidates = [line for line in b.splitlines() if "BMenuPage" in line or "MoreHoriz" in line]
        raise SystemExit("Could not locate the final BL-Menu tab: " + repr(candidates))
    line_start = b.rfind("\n", 0, session_at) + 1
    line_end = b.find("\n", session_at)
    if line_end < 0:
        raise SystemExit("BL-Menu page enum ends unexpectedly.")
    old_line = b[line_start:line_end]
    if "MoreHoriz" not in old_line:
        raise SystemExit("Unexpected final BL-Menu tab declaration: " + repr(old_line))
    indent = old_line[:len(old_line) - len(old_line.lstrip())]
    new_line = old_line.rstrip().rstrip(",") + ","
    added_line = indent + 'GAME("Игра", Icons.Outlined.Settings)'
    b = b[:line_start] + new_line + "\n" + added_line + b[line_end:]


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
    '''                                onClick = { page = BMenuPage.GAME }
                            )
                            BMenuAction(
                                title = "Консоль и логи",''',
    "route game settings into modern BL-Menu"
)

# Modern equivalent of the most-used old GameMenuSheet controls, with understandable labels.
b = replace_text_once(
    b,
    '''                        BMenuPage.CONTROLS -> {''',
    '''                        BMenuPage.GAME -> {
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
):
    b = add_import(b, imp)

# Make the glass lighter so the shared video is still visible through both panel and cards.
b = b.replace("private val BMenuSurface = Color(0xB04D637D)", "private val BMenuSurface = Color(0x8E4D637D)")
b = b.replace("private val BMenuCard = Color(0x884D6783)", "private val BMenuCard = Color(0x664D6783)")
B_MENU.write_text(b, encoding="utf-8")

g = GAME.read_text(encoding="utf-8")

# Disconnect the old settings callback regardless of formatting changes introduced by prior patches.
callback_pattern = re.compile(r"onOpenGameSettings\\s*=\\s*\\{.*?\\},", re.S)
g, callback_count = callback_pattern.subn("onOpenGameSettings = {},", g, count=1)
if callback_count != 1 and "onOpenGameSettings = {}," not in g:
    raise SystemExit("Could not locate the onOpenGameSettings callback in GameActivity.")

# Every in-game gear/FPS entry point now opens the modern BL-Menu.
g = g.replace("showInGameSettingsDialog = true", "showBLClientBMenu = true")

# The modern BL-Menu receives the old menu's saved settings and their live update callbacks.
g = replace_text_once(
    g,
    '''            onStretchMinecraftChange = onStretchMinecraftChange,
            onExitRequest = { showExitConfirmDialog = true }
        )''',
    '''            onStretchMinecraftChange = onStretchMinecraftChange,
            onExitRequest = { showExitConfirmDialog = true },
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
            onResolutionRatioChange = { ratio -> applyDynamicResolution(ratio) }
        )''',
    "wire settings into modern BL-Menu"
)

# Remove the previous GameMenuSheet call completely; its core options have moved to BL-Menu tabs.
start_call = g.find("        GameMenuSheet(")
if start_call >= 0:
    start_comment = g.rfind("        // Menu dalam game", 0, start_call)
    if start_comment < 0:
        start_comment = start_call
    end_anchor = '''            leftPanel = if (launcherSettings.streamerMode) streamerSidePanel else null
        )'''
    end_at = g.find(end_anchor, start_call)
    if end_at < 0:
        raise SystemExit("Could not find the end of the legacy GameMenuSheet call.")
    g = g[:start_comment] + g[end_at + len(end_anchor):]
elif "GameMenuSheet(" in g:
    raise SystemExit("Legacy GameMenuSheet call could not be located safely.")

if "GameMenuSheet(" in g:
    raise SystemExit("Legacy GameMenuSheet remains active in GameActivity.")
if "showInGameSettingsDialog = true" in g:
    raise SystemExit("An in-game entry point still opens the legacy settings sheet.")
if "showBLClientBMenu = true" not in g:
    raise SystemExit("No in-game entry point reaches the modern BL-Menu.")

GAME.write_text(g, encoding="utf-8")

# The splash state is process-local, not saved across Activity recreation. This prevents
# a restored "still showing" intro from appearing after the actual home screen has opened.
if SPLASH.is_file():
    replace_once(
        SPLASH,
        "var splashVisible by rememberSaveable { mutableStateOf(true) }",
        "var splashVisible by remember { mutableStateOf(true) }",
        "make startup animation process-local"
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

old_cancel = """Button(onClick = onCancel, modifier = Modifier.weight(1f).height(46.dp),
                            shape = RoundedCornerShape(13.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = Color.White, contentColor = Color.Black)) {"""
new_cancel = """OutlinedButton(onClick = onCancel, modifier = Modifier.weight(1f).height(46.dp),
                            shape = RoundedCornerShape(13.dp),
                            border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.42f)),
                            colors = ButtonDefaults.outlinedButtonColors(
                                containerColor = Color.White.copy(alpha = 0.10f), contentColor = Color.White
                            )) {"""
d = replace_text_once(d, old_cancel, new_cancel, "make cancel action translucent")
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
