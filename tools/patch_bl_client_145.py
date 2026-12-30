#!/usr/bin/env python3
"""BL-CLIENT 1.0.42: BL-Features, shared in-game toggles and expanded device telemetry."""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("Required Android source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, value: str) -> None:
    path = APP / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")

def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)

def ensure_import(source: str, value: str) -> str:
    line = "import " + value
    if line in source:
        return source
    package_end = source.find("\n")
    if package_end < 0:
        raise SystemExit("Package declaration is missing while adding " + value)
    return source[:package_end + 1] + "\n" + line + "\n" + source[package_end + 1:]

version_file = ROOT / "BL_CLIENT_VERSION"
version = version_file.read_text(encoding="utf-8").strip()
if version not in {"1.0.41", "1.0.42"}:
    raise SystemExit("Expected BL_CLIENT_VERSION 1.0.41/1.0.42, found " + repr(version))

font_asset = APP / "src/main/assets/fonts/Baloo2.ttf"
if not font_asset.is_file() or font_asset.stat().st_size < 20000:
    raise SystemExit("Required Baloo 2 font asset is missing.")

# A. Install all BL-Features sources after the legacy patch chain has completed.
for source_rel, target_rel in (
    ("BL-CLIENT-ANDROID/BLFeaturePrefs.kt", JAVA + "/core/settings/BLFeaturePrefs.kt"),
    ("BL-CLIENT-ANDROID/BLFeaturesScreen.kt", JAVA + "/ui/screens/BLFeaturesScreen.kt"),
    ("BL-CLIENT-ANDROID/BLFeaturesOverlay.kt", JAVA + "/ui/control/BLFeaturesOverlay.kt"),
    ("BL-CLIENT-ANDROID/BLCpuMonitorOverlay.kt", JAVA + "/ui/control/BLCpuMonitorOverlay.kt"),
    ("BL-CLIENT-ANDROID/BLLauncherChrome.kt", JAVA + "/ui/screens/BLLauncherChrome.kt"),
):
    source = ROOT / source_rel
    if not source.is_file():
        raise SystemExit("BL-Features source is missing: " + source_rel)
    target = APP / target_rel
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

# B. Add the new section to the existing three-line launcher menu.
chrome = read(JAVA + "/ui/screens/BLLauncherChrome.kt")
if 'BLQuickNavItem("BL-Features", "features")' not in chrome:
    chrome = once(
        chrome,
        '    BLQuickNavItem("FPS", "fps"),\n',
        '    BLQuickNavItem("FPS", "fps"),\n    BLQuickNavItem("BL-Features", "features"),\n',
        "BL-Features navigation item"
    )
write(JAVA + "/ui/screens/BLLauncherChrome.kt", chrome)

# C. Route the menu entry to the native Compose feature manager.
dashboard_rel = JAVA + "/ui/screens/DashboardScreen.kt"
dashboard = read(dashboard_rel)
route = '"features" -> BLFeaturesScreen(onNavigateBack = { currentTab = "home" }, modifier = Modifier.fillMaxSize())'
if route not in dashboard:
    pattern = re.compile(r'(?m)^(\s*)else -> SettingsScreen\(')
    dashboard, count = pattern.subn(
        lambda m: m.group(1) + route + "\n" + m.group(1) + "else -> SettingsScreen(",
        dashboard,
        count=1
    )
    if count != 1:
        raise SystemExit("Could not locate the DashboardScreen route switch for BL-Features.")
write(dashboard_rel, dashboard)

# D. Make the same four switches available in the in-game BL-Menu.
bmenu_rel = JAVA + "/BLClientBMenu.kt"
bmenu = read(bmenu_rel)
bmenu = ensure_import(bmenu, "androidx.compose.material3.Switch")
bmenu = ensure_import(bmenu, "androidx.compose.material3.SwitchDefaults")
bmenu = ensure_import(bmenu, "com.israadev.nuxlauncher.core.settings.BLFeaturePrefs")

enum_old = '    SESSION("Ещё", Icons.Outlined.MoreHoriz)\n}'
enum_new = '    SESSION("Ещё", Icons.Outlined.MoreHoriz),\n    FEATURES("Функции", Icons.Outlined.Tune)\n}'
bmenu = once(bmenu, enum_old, enum_new, "BL-Menu feature page enum")
bmenu = once(
    bmenu,
    '    var page by remember { mutableStateOf(BMenuPage.HOME) }\n',
    '    var page by remember { mutableStateOf(BMenuPage.HOME) }\n    val featureSettings by BLFeaturePrefs.settings.collectAsState()\n',
    "BL-Menu shared feature state"
)
bmenu = once(
    bmenu,
    '    LaunchedEffect(context) {\n        BLClientBMenuHotkey.load(context)\n    }',
    '    LaunchedEffect(context) {\n        BLClientBMenuHotkey.load(context)\n        BLFeaturePrefs.load(context)\n    }',
    "BL-Menu load shared feature settings"
)
features_page = '''                        BMenuPage.FEATURES -> {
                            BMenuSectionTitle("BL-FEATURES")
                            BMenuHint("Переключатели общие с главным меню лаунчера.")
                            BMenuToggle(
                                title = "CPS Counter",
                                subtitle = "Счётчик физических кликов мыши",
                                checked = featureSettings.cpsCounterEnabled,
                                onCheckedChange = { enabled ->
                                    BLFeaturePrefs.update(context) { it.copy(cpsCounterEnabled = enabled) }
                                }
                            )
                            BMenuToggle(
                                title = "Network HUD",
                                subtitle = "Индикатор сетевой телеметрии",
                                checked = featureSettings.networkHudEnabled,
                                onCheckedChange = { enabled ->
                                    BLFeaturePrefs.update(context) { it.copy(networkHudEnabled = enabled) }
                                }
                            )
                            BMenuToggle(
                                title = "Photo Mode",
                                subtitle = "Скрыть BL-HUD на время скриншота",
                                checked = featureSettings.photoModeEnabled,
                                onCheckedChange = { enabled ->
                                    BLFeaturePrefs.update(context) { it.copy(photoModeEnabled = enabled) }
                                }
                            )
                            BMenuToggle(
                                title = "Keystrokes HUD",
                                subtitle = "Показывать нажатия физической клавиатуры",
                                checked = featureSettings.keystrokesHudEnabled,
                                onCheckedChange = { enabled ->
                                    BLFeaturePrefs.update(context) { it.copy(keystrokesHudEnabled = enabled) }
                                }
                            )
                        }

'''
bmenu = once(
    bmenu,
    '                        BMenuPage.CONTROLS -> {',
    features_page + '                        BMenuPage.CONTROLS -> {',
    "BL-Menu feature page content"
)
toggle_helper = '''@Composable
private fun BMenuToggle(
    title: String,
    subtitle: String,
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit
) {
    val shape = RoundedCornerShape(12.dp)
    Row(
        modifier = Modifier.fillMaxWidth().clip(shape)
            .background(BMenuCard)
            .border(1.dp, BMenuLine.copy(alpha = 0.72f), shape)
            .padding(horizontal = 10.dp, vertical = 7.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(title, color = BMenuText, fontSize = 11.sp, fontWeight = FontWeight.Bold)
            Text(subtitle, color = BMenuMuted, fontSize = 8.5.sp, lineHeight = 11.sp, maxLines = 2)
        }
        Switch(
            checked = checked,
            onCheckedChange = onCheckedChange,
            colors = SwitchDefaults.colors(
                checkedThumbColor = Color(0xFF050505),
                checkedTrackColor = Color.White,
                uncheckedThumbColor = BMenuMuted,
                uncheckedTrackColor = Color(0xFF292929),
                uncheckedBorderColor = Color(0xFFBDBDBD).copy(alpha = 0.26f)
            )
        )
    }
}

'''
tab_marker = '@Composable\nprivate fun BMenuTabBar('
if "private fun BMenuToggle(" not in bmenu:
    if tab_marker not in bmenu:
        raise SystemExit("Could not locate the BL-Menu bottom tab bar.")
    bmenu = bmenu.replace(tab_marker, toggle_helper + tab_marker, 1)
write(bmenu_rel, bmenu)

# E. Capture physical keyboard and mouse button telemetry without consuming game input.
game_rel = JAVA + "/GameActivity.kt"
game = read(game_rel)
game = ensure_import(game, "com.israadev.nuxlauncher.ui.control.BLFeaturesTelemetry")
game = ensure_import(game, "androidx.compose.ui.zIndex")
key_anchor = '''        if (BLClientBMenuHotkey.handle(this, event)) return true

        // Controller:'''
key_replacement = '''        if (BLClientBMenuHotkey.handle(this, event)) return true
        BLFeaturesTelemetry.onKeyEvent(event, isPhysicalKeyboardKey(event))

        // Controller:'''
game = once(game, key_anchor, key_replacement, "physical keyboard telemetry")
mouse_anchor = '''        if (event.isFromSource(InputDevice.SOURCE_MOUSE) || event.isFromSource(InputDevice.SOURCE_MOUSE_RELATIVE)) {
            // Physical mouse action detected'''
mouse_replacement = '''        if (event.isFromSource(InputDevice.SOURCE_MOUSE) || event.isFromSource(InputDevice.SOURCE_MOUSE_RELATIVE)) {
            BLFeaturesTelemetry.onMouseEvent(event)
            // Physical mouse action detected'''
game = once(game, mouse_anchor, mouse_replacement, "physical mouse telemetry")
write(game_rel, game)

# F. Draw active BL-Features HUD elements above the game/control surface.
control_rel = JAVA + "/ui/control/ControlOverlay.kt"
control = read(control_rel)
if "BLFeaturesOverlay()" not in control:
    start = control.find("fun GameControlsLayer(")
    next_fn = control.find("\nprivate fun PlacedAt(", start)
    if start < 0 or next_fn < 0:
        raise SystemExit("Could not locate the end of GameControlsLayer for BL-Features HUD.")
    close = control.rfind("\n}", start, next_fn)
    if close < 0:
        raise SystemExit("GameControlsLayer closing brace not found.")
    control = control[:close] + "\n    BLFeaturesOverlay()\n" + control[close:]
write(control_rel, control)

# G. Version metadata for this test build only. Stable release branches are untouched.
version_file.write_text("1.0.42\n", encoding="utf-8")
gradle_path = APP / "build.gradle.kts"
gradle = gradle_path.read_text(encoding="utf-8")
gradle, changed = re.subn(r"(?m)^(\s*versionCode\s*=\s*)\d+\s*$", r"\g<1>1000042", gradle)
if changed != 1:
    raise SystemExit("Could not set Gradle versionCode to 1000042.")
lines = gradle.splitlines()
idx = next((i for i, line in enumerate(lines) if 'versionName = System.getenv("AMBER_VERSION_NAME")' in line), -1)
if idx < 0 or idx + 1 >= len(lines) or not lines[idx + 1].strip().startswith("?:"):
    raise SystemExit("Could not locate Gradle versionName fallback.")
indent = lines[idx + 1][:len(lines[idx + 1]) - len(lines[idx + 1].lstrip())]
lines[idx + 1] = indent + '?: "1.0.42"'
gradle_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

# H. Final structural checks. These are deliberately strict: fail the build, never ship a half-patched menu.
for rel, tokens in (
    (JAVA + "/core/settings/BLFeaturePrefs.kt", ("data class BLFeatureSettings", "fun load(", "fun update(")),
    (JAVA + "/ui/screens/BLFeaturesScreen.kt", ("BLFeaturesScreen(", "HUD И УПРАВЛЕНИЕ", "МОНИТОРИНГ ПРОИЗВОДИТЕЛЬНОСТИ", "Baloo2.ttf")),
    (JAVA + "/ui/control/BLFeaturesOverlay.kt", ("BLFeaturesTelemetry", "CPS", "KEYCODE_W", "PING —")),
    (JAVA + "/ui/control/BLCpuMonitorOverlay.kt", ("readBLGpuUsage", "GPU LOAD", "CPU CORES")),
    (JAVA + "/ui/screens/BLLauncherChrome.kt", ('BLQuickNavItem("BL-Features", "features")',)),
    (JAVA + "/ui/screens/DashboardScreen.kt", ('"features" -> BLFeaturesScreen(',)),
    (JAVA + "/BLClientBMenu.kt", ("BMenuPage.FEATURES", "BMenuToggle(", "BLFeaturePrefs.update")),
    (JAVA + "/GameActivity.kt", ("BLFeaturesTelemetry.onKeyEvent", "BLFeaturesTelemetry.onMouseEvent")),
    (JAVA + "/ui/control/ControlOverlay.kt", ("BLFeaturesOverlay()", "BLCpuMonitorOverlay("))
):
    content = read(rel)
    for token in tokens:
        if token not in content:
            raise SystemExit("BL-Features integration validation failed in " + rel + ": " + token)

print("BL-CLIENT 1.0.42: BL-Features navigation, synchronized launcher/in-game toggles, CPS/Keystrokes overlay input telemetry, HUD positioning, Android telemetry diagnostics and GPU-aware Dark Glass performance panel applied.")
