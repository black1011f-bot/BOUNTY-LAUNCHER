#!/usr/bin/env python3
"""BOUNTY CLIENT 0.9.7: robust HUD import, glass navigation, standalone FPS and clean updates."""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel):
    path = APP / rel
    if not path.is_file():
        raise SystemExit("0.9.7 required source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel, value):
    path = APP / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")

def once(source, old, new, label):
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)

# A. Install all BOUNTY-owned screens, the Glass design helper and the friendly game overlay.
copy_jobs = (
    ("BLDesignSystem.kt", JAVA + "/ui/screens/BLDesignSystem.kt"),
    ("BLFpsSettingsScreen.kt", JAVA + "/ui/screens/BLFpsSettingsScreen.kt"),
    ("BLThemesScreen.kt", JAVA + "/ui/screens/BLThemesScreen.kt"),
    ("BLTexturesScreen.kt", JAVA + "/ui/screens/BLTexturesScreen.kt"),
    ("BLGameLoadingOverlay.kt", JAVA + "/ui/components/GameLoadingOverlay.kt"),
    ("BountyHudPackManager.kt", JAVA + "/core/resourcepack/BountyHudPackManager.kt"),
)
for source_name, target_rel in copy_jobs:
    source = ROOT / "BL-CLIENT-ANDROID" / source_name
    if not source.is_file() or source.stat().st_size == 0:
        raise SystemExit("Missing BOUNTY 0.9.7 source: " + source_name)
    target = APP / target_rel
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

# B. Make the FPS screen the only place for memory, resolution scaling and FPS switches.
settings = read(JAVA + "/ui/screens/SettingsScreen.kt")
settings = once(
    settings,
    '            Icons.Outlined.Speed to "Производительность",\n',
    '',
    "remove Settings > Game > Performance tab"
)
settings = once(
    settings,
    'SettingsPage("Game › Performa", searching || (section == 0 && gameTab == 0))',
    'SettingsPage("Game › Performa", false)',
    "disable embedded performance page"
)
for old, new, label in (
    ('SettingsPage("Game › Grafis", searching || (section == 0 && gameTab == 1))',
     'SettingsPage("Game › Grafis", searching || (section == 0 && gameTab == 0))',
     "shift graphics tab"),
    ('SettingsPage("Game › Rekam & Streamer", searching || (section == 0 && gameTab == 2))',
     'SettingsPage("Game › Rekam & Streamer", searching || (section == 0 && gameTab == 1))',
     "shift recording tab"),
    ('SettingsPage("Game › Lanjutan", searching || (section == 0 && gameTab == 3))',
     'SettingsPage("Game › Lanjutan", searching || (section == 0 && gameTab == 2))',
     "shift advanced tab"),
):
    settings = once(settings, old, new, label)
if 'Icons.Outlined.Speed to "Performa"' in settings:
    raise SystemExit("The FPS tab is still inside Settings.")
write(JAVA + "/ui/screens/SettingsScreen.kt", settings)

# C. All sidebar destinations must go to their own screens; Versions opens version creation/selection.
dashboard = read(JAVA + "/ui/screens/DashboardScreen.kt")
if dashboard.count("currentTab = tab") != 2:
    raise SystemExit("Expected the two Home navigation callbacks; route mapping needs review.")
dashboard = dashboard.replace(
    "currentTab = tab",
    'currentTab = if (tab == "versions") "create_instance" else tab'
)
dashboard = once(
    dashboard,
    "                            else -> SettingsScreen(",
    "                            else -> if (currentTab == \"settings\") SettingsScreen(",
    "prevent unknown routes opening Settings"
)
required_routes = (
    '"crosshair" -> BLCrosshairSettingsScreen(',
    '"stretch" -> BLStretchSettingsScreen(',
    '"fps" -> BLFpsSettingsScreen(',
    '"themes" -> BLThemesScreen(',
    '"textures" -> BLTexturesScreen(',
    '"modules" -> ModsScreen(',
)
for route in required_routes:
    if route not in dashboard:
        raise SystemExit("Missing dedicated route: " + route)

# The 0.9.6 rail existed as a component but was never attached to the screen tree.
# Mount it as a persistent left rail and reserve its width so it cannot cover controls.
dashboard = once(
    dashboard,
    "        val (leftInset, rightInset) = rememberCameraSideInsets()",
    "        val (leftInset, rightInset) = rememberCameraSideInsets()\n"
    "        val navWidth = blLauncherSidebarWidth(LocalConfiguration.current.screenWidthDp)",
    "calculate persistent navigation rail width"
)
if dashboard.count("startInset = leftInset,") != 2:
    raise SystemExit("Expected desktop and home start insets for sidebar layout.")
dashboard = dashboard.replace("startInset = leftInset,", "startInset = leftInset + navWidth,")
dashboard = once(
    dashboard,
    ".padding(start = leftInset, end = rightInset)",
    ".padding(start = leftInset + navWidth, end = rightInset)",
    "reserve rail width for secondary screens"
)
dashboard = once(
    dashboard,
    "            }\n            }\n\n            // Beberapa partikel efek di atas UI",
    "            }\n"
    "            if (currentTab != \"gui_editor\") {\n"
    "                BLLauncherSidebar(\n"
    "                    currentTab = currentTab,\n"
    "                    width = navWidth,\n"
    "                    modifier = Modifier.align(Alignment.CenterStart),\n"
    "                    onNavigate = { tab ->\n"
    "                        currentTab = if (tab == \"versions\") \"create_instance\" else tab\n"
    "                    }\n"
    "                )\n"
    "            }\n"
    "            }\n\n            // Beberapa partikel efek di atas UI",
    "mount and wire persistent BOUNTY navigation rail"
)
write(JAVA + "/ui/screens/DashboardScreen.kt", dashboard)

# D. Make the selected rail item translucent glass instead of a solid white slab.
chrome = read(JAVA + "/ui/screens/BLLauncherChrome.kt")
chrome = once(
    chrome,
    '.background(if (active) Color.White else Color.Transparent, itemShape)\n'
    '                        .border(if (active) 1.dp else 0.dp, if (active) Color.White else Color.Transparent, itemShape)',
    '.blLiquidGlass(itemShape, selected = active)',
    "glass sidebar selection"
)
chrome = chrome.replace('tint = if (active) Color.Black else Color.White.copy(alpha = 0.80f),',
                        'tint = Color.White.copy(alpha = if (active) 1f else 0.80f),')
chrome = chrome.replace('color = if (active) Color.Black else Color.White.copy(alpha = 0.88f),',
                        'color = Color.White.copy(alpha = if (active) 1f else 0.88f),')
write(JAVA + "/ui/screens/BLLauncherChrome.kt", chrome)

# E. Auto-updater cleanup must recognize BOUNTY's real APK asset naming.
update_files = read(JAVA + "/core/update/UpdateFiles.kt")
update_files = once(
    update_files,
    'private val NAME = Regex("""^AmberLauncher-(.+?)(?:-(?:32|64)bit[A-Za-z0-9_-]*)?\\.apk(\\.part)?$""")',
    'private val NAME = Regex("""^(?:BL-Client-Android-|AmberLauncher-)(.+?)(?:-(?:32|64)bit[A-Za-z0-9_-]*)?\\.apk(\\.part)?$""")',
    "recognize BOUNTY update APK names"
)
write(JAVA + "/core/update/UpdateFiles.kt", update_files)

installer = read(JAVA + "/core/update/UpdateInstaller.kt")
installer = installer.replace('private const val SESSION_FILE_NAME = "AmberLauncher.apk"',
                              'private const val SESSION_FILE_NAME = "BL-Client.apk"')
installer = installer.replace("Berkas ini bukan APK AmberLauncher.", "Этот файл не является APK BOUNTY CLIENT.")
write(JAVA + "/core/update/UpdateInstaller.kt", installer)

prompt = read(JAVA + "/ui/dialogs/AmberUpdatePrompt.kt")
prompt = prompt.replace(
    "Android akan meminta konfirmasi pemasangan. Launcher tertutup selama pemasangan; buka lagi setelah selesai.",
    "Обновление установится поверх BOUNTY CLIENT. Игровые миры и настройки сохранятся — удалять приложение не нужно. Подтверди установку в окне Android."
)
prompt = prompt.replace(
    "Android perlu izin agar AmberLauncher bisa memasang pembaruannya sendiri.",
    "Android нужен один раз разрешить BOUNTY CLIENT устанавливать собственные обновления."
)
prompt = prompt.replace(
    'text = "Nyalakan \\"Izinkan dari sumber ini\\", lalu kembali ke sini. Pemasangan dilanjutkan otomatis."',
    'text = "Включи «Разрешить установку из этого источника», затем вернись сюда. Установка продолжится автоматически."'
)
if "Android perlu izin agar AmberLauncher" in prompt:
    raise SystemExit("Updater still displays upstream app branding.")
write(JAVA + "/ui/dialogs/AmberUpdatePrompt.kt", prompt)

# F. Loading overlay must never show raw JVM or loader logs to the player.
loading = read(JAVA + "/ui/components/GameLoadingOverlay.kt")
if "latestLog" in loading and "latestLog" in loading.split("fun GameLoadingOverlay", 1)[1]:
    # The BOUNTY overlay intentionally keeps the call signature for the existing GameScreen,
    # but must not interpolate the supplied log anywhere in visible UI.
    if "text = if (latestLog.isNotBlank()) latestLog" in loading:
        raise SystemExit("Raw latestLog is still visible in the BOUNTY game overlay.")
if "ВХОД В ИГРУ" not in loading or "Подготавливаем Minecraft" not in loading:
    raise SystemExit("Friendly BOUNTY game-start message was not copied.")
write(JAVA + "/ui/components/GameLoadingOverlay.kt", loading)

# G. Ensure every expected screen and the signed APK workflow are built from the same sources.
for rel in (
    JAVA + "/ui/screens/BLFpsSettingsScreen.kt",
    JAVA + "/ui/screens/BLThemesScreen.kt",
    JAVA + "/ui/screens/BLTexturesScreen.kt",
    JAVA + "/core/resourcepack/BountyHudPackManager.kt",
):
    if not (APP / rel).is_file():
        raise SystemExit("Missing final BOUNTY screen: " + rel)

print("BL-Client 0.9.7: safe HUD extraction, standalone FPS route, glass navigation, in-place update naming and clean game loading UI applied.")
