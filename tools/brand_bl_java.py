#!/usr/bin/env python3
"""Apply BL-Client Android branding to the pinned Java launcher source tree."""
from pathlib import Path
import shutil
import re
import base64
import hashlib

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"

def replace(path: Path, old: str, new: str, label: str, count: int = 1):
    text = path.read_text(encoding="utf-8")
    found = text.count(old)
    if found < count:
        raise SystemExit(f"{label}: expected {count} match(es), got {found} in {path}")
    path.write_text(text.replace(old, new, count), encoding="utf-8")

# App identity and version. Keep the Kotlin namespace stable; changing it would require
# a risky package-wide migration. The installed Android package is BL-Client's own ID.
gradle = APP / "build.gradle.kts"
replace(gradle, 'applicationId = "com.itsvynzzzz.amberlauncher"',
        'applicationId = "com.bountygaming.blclient"', "applicationId")
version_file = ROOT / "BL_CLIENT_VERSION"
version_name = version_file.read_text(encoding="utf-8").strip()
if not re.fullmatch(r"\d+\.\d+\.\d+", version_name):
    raise SystemExit(f"Invalid BL_CLIENT_VERSION: {version_name!r}")

# Derive Android's versionCode from the release version, not the Actions run number.
# This keeps every future stable APK installable over older releases even if a workflow
# is renamed or moved to a different branch (where the run counter would reset).
major, minor, patch = (int(part) for part in version_name.split("."))
if minor > 999 or patch > 999:
    raise SystemExit("BL_CLIENT_VERSION minor/patch values must be below 1000.")
version_code = major * 1_000_000 + minor * 1_000 + patch
if version_code < 592 or version_code >= 2_100_000_000:
    raise SystemExit(f"Unsafe Android versionCode {version_code}; expected a value above 1.0.28.")
replace(
    gradle,
    'versionCode = System.getenv("GITHUB_RUN_NUMBER")?.toIntOrNull()?.let { 100 + it } ?: 10',
    f"versionCode = {version_code}",
    "versionCode"
)
replace(gradle, '?: "${baseVersionName()}+dev"',
        f'?: "{version_name}"', "default versionName")

strings = APP / "src/main/res/values/strings.xml"
replace(strings, "<string name=\"app_name\">AmberLauncher</string>",
        "<string name=\"app_name\">BL-Client</string>", "app label")

manifest = APP / "src/main/AndroidManifest.xml"
manifest_text = manifest.read_text(encoding="utf-8")
manifest_text = manifest_text.replace('android:label="AmberLauncher — Mod"', 'android:label="BL-Client — Мод"')
manifest_text = manifest_text.replace('android:label="AmberLauncher — Modpack"', 'android:label="BL-Client — Сборка"')
manifest_text = manifest_text.replace('android:label="AmberLauncher — Resource Pack"', 'android:label="BL-Client — Текстуры"')
manifest_text = manifest_text.replace('android:label="AmberLauncher — Shaderpack"', 'android:label="BL-Client — Шейдеры"')
manifest.write_text(manifest_text, encoding="utf-8")

settings = ROOT / "third_party/AmberLauncher/settings.gradle.kts"
replace(settings, 'rootProject.name = "AmberLauncher"',
        'rootProject.name = "BL-Client"', "Gradle project name")

# Black/white visual identity: remove the upstream yellow/amber accent choices and make
# the single default accent white. Preserve layout, settings and control functionality.
theme = APP / "src/main/java/com/israadev/nuxlauncher/ui/theme/AmberTheme.kt"
t = theme.read_text(encoding="utf-8")
t = t.replace('val Yellow = Color(0xFFFFD60A)', 'val Yellow = Color(0xFFF2F3F5)')
t = t.replace('val YellowSoft = Color(0xFFFFE566)', 'val YellowSoft = Color(0xFFFFFFFF)')
t = t.replace('val YellowTint = Color(0x26FFD60A)', 'val YellowTint = Color(0x26FFFFFF)')
t = t.replace('val Danger = Color(0xFFFF5A4D)', 'val Danger = Color(0xFFB8BDC5)')
t = t.replace('val DangerSoft = Color(0xFFFFA399)', 'val DangerSoft = Color(0xFFD5D8DE)')
t = t.replace('val DangerTint = Color(0x1FFF5A4D)', 'val DangerTint = Color(0x1FFFFFFF)')
t = t.replace('val Good = Color(0xFF34D399)', 'val Good = Color(0xFFE3E6EB)')
theme.write_text(t, encoding="utf-8")

ui = APP / "src/main/java/com/israadev/nuxlauncher/ui/theme/AmberUi.kt"
u = ui.read_text(encoding="utf-8")
start = u.index("val AMBER_ACCENTS = listOf(")
end = u.index("\n)\n", start) + 3
u = u[:start] + '''val AMBER_ACCENTS = listOf(
    accentOf("white", "Белый", Color(0xFFE9EBEF))
)
''' + u[end:]
u = re.sub(r'val AMBER_QUICK_SOLID_IDS = listOf\\([^\\n]*\\)',
           'val AMBER_QUICK_SOLID_IDS = listOf("white")', u)
u = re.sub(r'val AMBER_QUICK_GRADIENT_IDS = listOf\\([^\\n]*\\)',
           'val AMBER_QUICK_GRADIENT_IDS = emptyList<String>()', u)
ui.write_text(u, encoding="utf-8")

tokens = APP / "src/main/java/com/israadev/nuxlauncher/ui/theme/NuxDesignTokens.kt"
x = tokens.read_text(encoding="utf-8")
for old, new in {
    "Color(0xFFE11D48)": "Color(0xFFB8BDC5)",
    "Color(0xFFFF8A00)": "Color(0xFFD5D8DE)",
    "Color(0xFFFBBF24)": "Color(0xFFE5E7EB)",
    "Color(0xFF38BDF8)": "Color(0xFFD5D9E0)",
    "Color(0xFFC084FC)": "Color(0xFFC5CAD2)",
    "Color(0xFF16A34A)": "Color(0xFFE5E7EB)",
}.items():
    x = x.replace(old, new)
tokens.write_text(x, encoding="utf-8")

# Dark system bars/background to match the monochrome launcher.
theme_xml = APP / "src/main/res/values/themes.xml"
tx = theme_xml.read_text(encoding="utf-8")
tx = tx.replace("#FFF6E5", "#08090B")
theme_xml.write_text(tx, encoding="utf-8")

# Use the user-provided Bounty icon. Try the original 512px WebP assets first.
# Some exported WebP files in the repository contain a broken frame table; verify the
# full decode and fall back to the bundled launcher PNG instead of shipping a blank icon.
from PIL import Image, UnidentifiedImageError

icon_candidates = [
    ROOT / "BL-CLIENT-ANDROID/assets/bounty_client_app_icon.webp",
    ROOT / "BOUNTY-LAUNCHER-MOBILE/app/src/main/res/drawable-nodpi/bl_overlay_user.webp",
    ROOT / "BOUNTY-LAUNCHER-MOBILE/app/src/main/res/drawable-nodpi/bounty_launcher_user.webp",
    ROOT / "BOUNTY-LAUNCHER-MOBILE/app/src/main/res/mipmap-nodpi/ic_launcher.png",
]
source_icon = None
icon_image = None
icon_errors = []
for candidate in icon_candidates:
    if not candidate.is_file():
        icon_errors.append(f"{candidate}: missing")
        continue
    try:
        with Image.open(candidate) as opened_icon:
            opened_icon.load()
            if opened_icon.format not in ("WEBP", "PNG"):
                raise ValueError(f"unsupported image format {opened_icon.format!r}")
            if opened_icon.width < 48 or opened_icon.height < 48:
                raise ValueError(f"image is too small: {opened_icon.size}")
            if opened_icon.width != opened_icon.height:
                raise ValueError(f"app icon must be square: {opened_icon.size}")
            icon_image = opened_icon.convert("RGBA")
            source_icon = candidate
            break
    except Exception as exc:
        icon_errors.append(f"{candidate.name}: {exc}")

if icon_image is None or source_icon is None:
    raise SystemExit("No usable Bounty app icon could be decoded: " + "; ".join(icon_errors))

# The installed app icon must be the dedicated BL-Client mark (BL monogram + gear),
# never the B-Menu cube/banner artwork or a legacy launcher icon.
preferred_bl_icon = ROOT / "BL-CLIENT-ANDROID/assets/bounty_client_app_icon.webp"
if preferred_bl_icon.is_file() and source_icon != preferred_bl_icon:
    raise SystemExit("BL-Client app icon selection changed unexpectedly; refusing to use a menu/banner icon.")

# Normalize the master to a true 512px transparent PNG. The 64px legacy PNG fallback
# is enlarged only when the two original 512px WebP assets cannot be decoded.
icon_image = icon_image.resize((512, 512), Image.Resampling.LANCZOS)
rgb_ranges = icon_image.convert("RGB").getextrema()
if max(channel[1] - channel[0] for channel in rgb_ranges) < 2:
    raise SystemExit("The supplied Bounty app icon looks blank.")
if icon_image.getbbox() is None:
    raise SystemExit("The supplied Bounty app icon is fully transparent.")

drawable = APP / "src/main/res/drawable-nodpi"
drawable.mkdir(parents=True, exist_ok=True)
icon_master = drawable / "bl_client_icon.png"
icon_image.save(icon_master, format="PNG", optimize=True)

# Dedicated adaptive icon for Android 8+.
res = APP / "src/main/res"
(res / "values").mkdir(parents=True, exist_ok=True)
(res / "values/bl_client_colors.xml").write_text(
    '<resources><color name="bl_client_icon_background">#08090B</color></resources>\n',
    encoding="utf-8"
)
foreground = res / "drawable/bl_client_icon_foreground.xml"
foreground.parent.mkdir(parents=True, exist_ok=True)
foreground.write_text('''<layer-list xmlns:android="http://schemas.android.com/apk/res/android">
    <item
        android:drawable="@drawable/bl_client_icon"
        android:gravity="center"
        android:width="72dp"
        android:height="72dp" />
</layer-list>
''', encoding="utf-8")

adaptive_dir = res / "mipmap-anydpi-v26"
adaptive_dir.mkdir(parents=True, exist_ok=True)
adaptive = '''<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/bl_client_icon_background" />
    <foreground android:drawable="@drawable/bl_client_icon_foreground" />
    <monochrome android:drawable="@drawable/bl_client_icon_foreground" />
</adaptive-icon>
'''
(adaptive_dir / "bl_client_launcher_icon.xml").write_text(adaptive, encoding="utf-8")

# Legacy launchers and OEM icon pickers receive actual density-specific PNG files.
for density, pixels in (("mdpi", 48), ("hdpi", 72), ("xhdpi", 96), ("xxhdpi", 144), ("xxxhdpi", 192)):
    density_dir = res / f"mipmap-{density}"
    density_dir.mkdir(parents=True, exist_ok=True)
    stale_xml = density_dir / "bl_client_launcher_icon.xml"
    if stale_xml.exists():
        stale_xml.unlink()
    icon_image.resize((pixels, pixels), Image.Resampling.LANCZOS).save(
        density_dir / "bl_client_launcher_icon.png", format="PNG", optimize=True
    )

# Wire the main application and all four "Open with" aliases to the same Bounty icon.
manifest = APP / "src/main/AndroidManifest.xml"
manifest_text = manifest.read_text(encoding="utf-8")
manifest_text, icon_count = re.subn(
    r'android:icon="@mipmap/ic_launcher"',
    'android:icon="@mipmap/bl_client_launcher_icon"',
    manifest_text
)
manifest_text, round_count = re.subn(
    r'android:roundIcon="@mipmap/ic_launcher_round"',
    'android:roundIcon="@mipmap/bl_client_launcher_icon"',
    manifest_text
)
if icon_count != 5:
    raise SystemExit(f"Expected main app + four import-alias icons to be replaced, got {icon_count}.")
if round_count != 1:
    raise SystemExit(f"Expected one roundIcon reference to be replaced, got {round_count}.")
manifest.write_text(manifest_text, encoding="utf-8")

import xml.etree.ElementTree as ET
android_ns = "{http://schemas.android.com/apk/res/android}"
manifest_root = ET.fromstring(manifest_text)
application_node = manifest_root.find("application")
if application_node is None:
    raise SystemExit("AndroidManifest.xml has no application element.")
expected_icon_ref = "@mipmap/bl_client_launcher_icon"
if application_node.get(android_ns + "icon") != expected_icon_ref:
    raise SystemExit("Main application does not use the Bounty launcher icon.")
if application_node.get(android_ns + "roundIcon") != expected_icon_ref:
    raise SystemExit("Main application roundIcon does not use the Bounty launcher icon.")
aliases = application_node.findall("activity-alias")
if len(aliases) != 4:
    raise SystemExit(f"Expected four import aliases, got {len(aliases)}.")
for alias in aliases:
    if alias.get(android_ns + "icon") != expected_icon_ref:
        raise SystemExit(f"Import alias {alias.get(android_ns + 'name')} does not use the Bounty icon.")

required_icons = [
    icon_master,
    foreground,
    adaptive_dir / "bl_client_launcher_icon.xml",
    *[res / f"mipmap-{density}/bl_client_launcher_icon.png"
      for density in ("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi")],
]
missing_icons = [str(path) for path in required_icons if not path.is_file() or path.stat().st_size == 0]
if missing_icons:
    raise SystemExit("Bounty icon resources missing or empty: " + ", ".join(missing_icons))

print(f"Bounty app icon loaded from {source_icon.name}; 512px master, 5 PNG mipmaps and 5 manifest icon references verified.")

# Keep the original open-source license and third-party notices intact.

# Install the original BL-Client interface sources into the Java launcher module.
# The upstream Java/runtime and installation core stays intact; the screens used by players are BL-owned.
custom_ui = ROOT / "BL-CLIENT-ANDROID"
ui_target = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens"
ui_target.mkdir(parents=True, exist_ok=True)
for ui_file in ("BLHomeScene.kt", "BLLaunchExperience.kt"):
    source = custom_ui / ui_file
    if not source.is_file():
        raise SystemExit(f"BL-Client UI source is missing: {source}")
    shutil.copy2(source, ui_target / ui_file)

# Replace the old home entry with the BL dashboard while retaining the real instance, account,
# download, modloader, renderer, and game-launch flows wired in DashboardScreen.
dashboard = ui_target / "DashboardScreen.kt"
replace(
    dashboard,
    '    var showAboutDialog by remember { mutableStateOf(false) }',
    '    var showAboutDialog by remember { mutableStateOf(false) }\n    var showBlGuide by remember { mutableStateOf(false) }',
    "BL guide state"
)
replace(
    dashboard,
    '                        HomeScene(\n                            instance = selectedInstance,',
    '                        BLHomeScene(\n                            instance = selectedInstance,',
    "BL home screen entry"
)
replace(
    dashboard,
    '                            rendererLabel = rendererLabel,\n                            onOpenAbout = { showAboutDialog = true },',
    '                            rendererLabel = rendererLabel,\n                            onOpenAbout = { showAboutDialog = true },\n                            onOpenHelp = { showBlGuide = true },',
    "BL help action"
)
replace(
    dashboard,
    '        if (showAboutDialog) {',
    '        if (showBlGuide) {\n            BLGuideDialog(onDismiss = { showBlGuide = false })\n        }\n\n        if (showAboutDialog) {',
    "BL help dialog"
)

# Add a BL-branded animated startup and first-run guide around the real launcher dashboard.
main_activity = APP / "src/main/java/com/israadev/nuxlauncher/MainActivity.kt"
replace(
    main_activity,
    'import com.israadev.nuxlauncher.ui.screens.DashboardScreen',
    'import com.israadev.nuxlauncher.ui.screens.DashboardScreen\nimport com.israadev.nuxlauncher.ui.screens.BLLaunchExperience',
    "BL launch experience import"
)
replace(
    main_activity,
    '                                    DashboardScreen()',
    '                                    BLLaunchExperience { DashboardScreen() }',
    "BL startup experience"
)
replace(
    main_activity,
    'mutableStateOf(!com.israadev.nuxlauncher.ui.components.ChristmasWelcomeState.pending(SettingsManager.settings.value))',
    'mutableStateOf(true)',
    "disable unrelated seasonal welcome"
)
replace(
    main_activity,
    '                            com.israadev.nuxlauncher.ui.components.ChristmasWelcome(\n                                enabled = introDone && migrationIdle,\n                                onFinished = { welcomeDone = true }\n                            )\n',
    '',
    "remove seasonal welcome"
)


# Open the BL in-game menu automatically as soon as Minecraft finishes rendering.
# No edge swipe or hidden activation strip is required. The existing menu control can reopen it later.
game_activity = APP / "src/main/java/com/israadev/nuxlauncher/GameActivity.kt"
replace(
    game_activity,
    "    var showInGameSettingsDialog by remember { mutableStateOf(false) }\n",
    "    var showInGameSettingsDialog by remember { mutableStateOf(false) }\n    var blMenuAutoOpened by remember { mutableStateOf(false) }\n    LaunchedEffect(isGameRendering) {\n        if (isGameRendering && !blMenuAutoOpened) {\n            showInGameSettingsDialog = true\n            blMenuAutoOpened = true\n        }\n    }\n",
    "BL automatic in-game menu"
)

# The Android product is Minecraft Java Edition only. Hide the unrelated experimental engine
# from the version/instance picker while leaving the underlying source available for legal history.
create_instance = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/CreateInstanceScreen.kt"
replace(
    create_instance,
    '    CiLoader(StarlingEngine.LOADER_ID, StarlingEngine.DISPLAY_NAME, Icons.Outlined.ViewInAr),\n',
    '',
    "Minecraft Java-only loader picker"
)

# Remove upstream product naming from player-facing screens while keeping the legal source list
# in About intact. The first About project card continues to identify AmberLauncher as an upstream.
settings_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt"
settings_text = settings_screen.read_text(encoding="utf-8")
for old, new in (
    ("Menampilkan AmberLauncher beserta versi Minecraft", "Menampilkan BL-Client beserta versi Minecraft"),
    ("logo AmberLauncher menjadi gambar kecil", "logo BL-Client menjadi gambar kecil"),
    ("profil Discord menampilkan AmberLauncher dengan keterangan", "profil Discord menampilkan BL-Client dengan keterangan"),
    ("Default memakai tema AmberLauncher sendiri.", "Default memakai tema BL-Client sendiri."),
):
    if old not in settings_text:
        raise SystemExit(f"BL-Client settings wording not found: {old}")
    settings_text = settings_text.replace(old, new)
settings_screen.write_text(settings_text, encoding="utf-8")

help_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/AmberHelpDialog.kt"
help_text = help_screen.read_text(encoding="utf-8")
for old, new in (
    ("Data di folder AmberLauncher sendiri (Android/data)", "Data BL-Client di Android/data"),
    ("dibuka langsung dengan AmberLauncher dari pengelola file", "dibuka langsung dengan BL-Client dari pengelola file"),
):
    if old not in help_text:
        raise SystemExit(f"BL-Client help wording not found: {old}")
    help_text = help_text.replace(old, new)
help_screen.write_text(help_text, encoding="utf-8")

about_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/NuxAboutDialog.kt"
about_text = about_screen.read_text(encoding="utf-8")
for old, new in (
    (
        'description = "Peluncur ini. Kode sumbernya terbuka dan boleh dipelajari, diubah, dan dibagikan lagi dengan syarat GPL-3.0 yang sama."',
        'description = "Компоненты Minecraft Java, используемые в BL-Client. Сохранены лицензия GPL-3.0 и авторские уведомления разработчиков."'
    ),
    ('title = "Tentang AmberLauncher"', 'title = "Tentang BL-Client"'),
    (
        'body = "AmberLauncher adalah peluncur independen hasil modifikasi dari NUX Launcher, yang sendirinya berasal dari Zalith Launcher 2 dan PojavLauncher. Aplikasi ini bukan aplikasi resmi Zalith Launcher Team, NUX Launcher, maupun Mojang Studios."',
        'body = "BL-Client — клиент Minecraft Java Edition для Android от Bounty Gaming. Интерфейс и пользовательские функции разработаны специально для BL-Client. Авторские уведомления, открытые лицензии и список используемых компонентов сохранены в разделе источников. BL-Client не является официальным приложением Mojang Studios или Microsoft."'
    ),
    ('subtitle = "Lisensi yang menaungi AmberLauncher."', 'subtitle = "Lisensi BL-Client dan kepatuhan terhadap komponen sumber terbuka."'),
    ('text = "AmberLauncher",', 'text = "BL-Client",'),
):
    if old not in about_text:
        raise SystemExit(f"BL-Client About wording not found: {old[:80]}")
    about_text = about_text.replace(old, new, 1)
about_screen.write_text(about_text, encoding="utf-8")


# Redirect self-update metadata to the Bounty Gaming repository and remove upstream social/donation links.
app_links = APP / "src/main/java/com/israadev/nuxlauncher/AppLinks.kt"
app_links_text = app_links.read_text(encoding="utf-8")
for old, new in (
    ('const val DONATE_URL = "https://sociabuzz.com/amberlauncher/tribe"', 'const val DONATE_URL = ""'),
    ('const val DISCORD_URL = "https://discord.gg/NHNf9T4kuf"', 'const val DISCORD_URL = ""'),
    ('const val TIKTOK_URL = "https://www.tiktok.com/@itsvynzz_"', 'const val TIKTOK_URL = ""'),
    ('const val GITHUB_REPO = "ItsVynzzzz/AmberLauncher"', 'const val GITHUB_REPO = "black1011f-bot/BOUNTY-LAUNCHER"'),
):
    if old not in app_links_text:
        raise SystemExit(f"BL-Client app link not found: {old}")
    app_links_text = app_links_text.replace(old, new)
app_links.write_text(app_links_text, encoding="utf-8")

discord_composer = APP / "src/main/java/com/israadev/nuxlauncher/discord/DiscordPresenceComposer.kt"
discord_text = discord_composer.read_text(encoding="utf-8")
for old, new in (
    ('const val APP_NAME = "AmberLauncher"', 'const val APP_NAME = "BL-Client"'),
    (
        '"https://raw.githubusercontent.com/ItsVynzzzz/AmberLauncher/main/app/src/main/res/mipmap-xxxhdpi/ic_launcher.png"',
        '"https://raw.githubusercontent.com/black1011f-bot/BOUNTY-LAUNCHER/bl-client-android-amber/BOUNTY-LAUNCHER-MOBILE/app/src/main/res/drawable-nodpi/bounty_launcher_user.webp"'
    ),
):
    if old not in discord_text:
        raise SystemExit(f"BL-Client Discord field not found: {old[:80]}")
    discord_text = discord_text.replace(old, new)
discord_composer.write_text(discord_text, encoding="utf-8")

update_manager = APP / "src/main/java/com/israadev/nuxlauncher/core/update/UpdateManager.kt"
replace(
    update_manager,
    'userAgent = "AmberLauncher/',
    'userAgent = "BL-Client/',
    "BL-Client update user agent"
)

update_prompt = APP / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/AmberUpdatePrompt.kt"
replace(
    update_prompt,
    "Android perlu izin agar AmberLauncher bisa memasang pembaruannya sendiri.",
    "Разреши BL-Client устанавливать обновления приложения.",
    "BL-Client update permission prompt"
)

print("BL-Client branding applied.")


# ---------------------------------------------------------------------------
# BL-Client 0.5.8: complete visual pass for all major Android sections.
# ---------------------------------------------------------------------------
import math
import re
import struct
import wave

bl_custom = ROOT / "BL-CLIENT-ANDROID"
bl_assets = bl_custom / "assets"
bl_ui = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens"
bl_components = APP / "src/main/java/com/israadev/nuxlauncher/ui/components"
bl_resources = APP / "src/main/res"

bl_ui.mkdir(parents=True, exist_ok=True)
bl_components.mkdir(parents=True, exist_ok=True)

font_target = bl_resources / "font/bl_onest.ttf"
font_target.parent.mkdir(parents=True, exist_ok=True)
font_payload = re.sub(r"\s+", "", (bl_assets / "bl_onest.ttf.b64").read_text(encoding="ascii"))
font_target.write_bytes(base64.b64decode(font_payload, validate=True))
if font_target.stat().st_size < 100_000:
    raise SystemExit("Onest font asset is missing or unexpectedly small.")
art_target = bl_resources / "drawable-nodpi/bl_minecraft_world.webp"
art_source = bl_assets / "bl_minecraft_world.webp"
if not art_source.is_file():
    raise SystemExit("BOUNTY Minecraft world artwork asset is missing.")
art_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(art_source, art_target)

for source_name in ("BLDesignSystem.kt", "BLInstalledVersions.kt", "BLLaunchExperience.kt"):
    shutil.copy2(bl_custom / source_name, bl_ui / source_name)
shutil.copy2(bl_custom / "BLSoundEffects.kt", bl_components / "BLSoundEffects.kt")

def write_bl_click_sound(path):
    sample_rate = 44100
    duration = 0.105
    frames = int(sample_rate * duration)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        pcm = bytearray()
        for i in range(frames):
            t = i / sample_rate
            phase = t / duration
            freq = 1040.0 - 500.0 * phase
            envelope = min(1.0, t / 0.004) * math.exp(-phase * 5.2)
            tone = math.sin(2.0 * math.pi * freq * t)
            overtone = 0.22 * math.sin(2.0 * math.pi * freq * 2.01 * t)
            low = 0.12 * math.sin(2.0 * math.pi * 175.0 * t) * math.exp(-phase * 18.0)
            sample = max(-1.0, min(1.0, (tone + overtone) * envelope * 0.34 + low))
            pcm.extend(struct.pack("<h", int(sample * 32767)))
        wav.writeframes(bytes(pcm))

write_bl_click_sound(bl_resources / "raw/bl_ui_click.wav")

accounts_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/AccountsScreen.kt"
replace(
    accounts_screen,
    """    ) {
        // Baris atas: navigasi di kiri, tambah akun di kanan""",
    """    ) {
        BLSectionHeader(
            title = "АККАУНТЫ",
            subtitle = "Профили, авторизация и оформление персонажа"
        )
        Spacer(Modifier.height(9.dp))
        // Baris atas: navigasi di kiri, tambah akun di kanan""",
    "BL accounts section redesign"
)

mods_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/ModsScreen.kt"
replace(
    mods_screen,
    """    ) {
        // =========================================================================
        // BARIS ATAS: navigasi (kembali, jenis, akun, pengaturan) | sumber | pencarian""",
    """    ) {
        BLSectionHeader(
            title = "МОДЫ И КОНТЕНТ",
            subtitle = "Моды, карты, текстуры, шейдеры и готовые сборки"
        )
        Spacer(Modifier.height(9.dp))
        // =========================================================================
        // BARIS ATAS: navigasi (kembali, jenis, akun, pengaturan) | sumber | pencarian""",
    "BL mods section redesign"
)

settings_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt"
replace(
    settings_screen,
    """    ) {
        // Baris atas: navigasi di kiri, kolom cari di kanan (di jendela Mode Desktop: kolom cari saja).""",
    """    ) {
        if (!embedded) {
            BLSectionHeader(
                title = "НАСТРОЙКИ",
                subtitle = "Графика, производительность, память и управление"
            )
            Spacer(Modifier.height(9.dp))
        }
        // Baris atas: навигация и поиск настроек.""",
    "BL settings section redesign"
)

create_instance = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/CreateInstanceScreen.kt"
ci_text = create_instance.read_text(encoding="utf-8")
if "import androidx.compose.runtime.collectAsState" not in ci_text:
    anchor = "import androidx.compose.runtime.Composable"
    if anchor not in ci_text:
        raise SystemExit("CreateInstanceScreen runtime import anchor missing")
    ci_text = ci_text.replace(anchor, "import androidx.compose.runtime.collectAsState\n" + anchor, 1)
if "import com.israadev.nuxlauncher.core.instance.InstanceManager" not in ci_text:
    anchor = "import com.israadev.nuxlauncher.core.manifest.MojangManifestService"
    if anchor in ci_text:
        ci_text = ci_text.replace(anchor, "import com.israadev.nuxlauncher.core.instance.InstanceManager\n" + anchor, 1)
    else:
        anchor = "import com.israadev.nuxlauncher.core.models.Instance"
        if anchor not in ci_text:
            raise SystemExit("CreateInstanceScreen model import anchor missing")
        ci_text = ci_text.replace(anchor, "import com.israadev.nuxlauncher.core.instance.InstanceManager\n" + anchor, 1)

state_anchor = "    val context = LocalContext.current"
if state_anchor not in ci_text:
    raise SystemExit("CreateInstanceScreen context state anchor missing")
ci_text = ci_text.replace(
    state_anchor,
    state_anchor + """
    val installedInstances by InstanceManager.instances.collectAsState()
    var showInstalledVersions by remember { mutableStateOf(false) }""",
    1
)

create_header_anchor = """    ) {
        // =========================================================================
        // BARIS ATAS: navigasi | ringkasan pilihan + nama instance + tombol Install"""
if create_header_anchor not in ci_text:
    raise SystemExit("CreateInstanceScreen layout anchor missing")
create_header_insert = """    ) {
        BLSectionHeader(
            title = "НОВАЯ СБОРКА",
            subtitle = "Выбери версию Minecraft и загрузчик",
            actionLabel = "УСТАНОВЛЕНО: ${installedInstances.count { it.isDownloaded }}",
            onAction = { showInstalledVersions = true }
        )
        Spacer(Modifier.height(9.dp))
        if (showInstalledVersions) {
            BLInstalledVersionsDialog(
                instances = installedInstances.filter { it.isDownloaded }.sortedByDescending { it.name },
                onDismiss = { showInstalledVersions = false },
                onSelect = { chosen ->
                    InstanceManager.selectInstance(chosen)
                    showInstalledVersions = false
                    onNavigateBack()
                }
            )
        }
        // =========================================================================
        // BARIS ATAS: navigasi | ringkasan pilihan + nama instance + tombol Install"""
ci_text = ci_text.replace(create_header_anchor, create_header_insert, 1)

old_load = """    LaunchedEffect(reloadTick) {
        isLoadingVersions = true
        manifestError = false
        val manifest = MojangManifestService.getVersionManifest().getOrNull()
        if (manifest != null) {
            versionsList = manifest.versions
        } else {
            manifestError = true
        }
        isLoadingVersions = false
    }"""
new_load = """    LaunchedEffect(reloadTick) {
        isLoadingVersions = true
        manifestError = false
        val cachedManifest = MojangManifestService
            .getVersionManifest(context = context, cacheOnly = true)
            .getOrNull()
        if (cachedManifest != null) {
            versionsList = cachedManifest.versions
            isLoadingVersions = false
        }
        val freshManifest = MojangManifestService
            .getVersionManifest(forceRefresh = true, context = context)
            .getOrNull()
        if (freshManifest != null) {
            versionsList = freshManifest.versions
        } else if (versionsList.isEmpty()) {
            manifestError = true
        }
        isLoadingVersions = false
    }"""
if old_load not in ci_text:
    raise SystemExit("Version manifest loading block not found")
ci_text = ci_text.replace(old_load, new_load, 1)
old_loading = "val listLoading = !isEngine && !isModpack && (isLoadingVersions || supportedPending)"
if old_loading not in ci_text:
    raise SystemExit("Version listLoading expression missing")
ci_text = ci_text.replace(old_loading, "val listLoading = !isEngine && !isModpack && isLoadingVersions", 1)
create_instance.write_text(ci_text, encoding="utf-8")

manifest_path = APP / "src/main/java/com/israadev/nuxlauncher/core/manifest/MojangManifestService.kt"
manifest_text = manifest_path.read_text(encoding="utf-8")
if "import android.content.Context" not in manifest_text:
    manifest_text = manifest_text.replace(
        "import com.google.gson.Gson",
        "import android.content.Context\nimport java.io.File\nimport com.google.gson.Gson",
        1
    )
old_signature = "suspend fun getVersionManifest(forceRefresh: Boolean = false): Result<VersionManifest> = withContext(Dispatchers.IO) {"
new_signature = "suspend fun getVersionManifest(forceRefresh: Boolean = false, context: Context? = null, cacheOnly: Boolean = false): Result<VersionManifest> = withContext(Dispatchers.IO) {"
if old_signature not in manifest_text:
    raise SystemExit("Mojang manifest function signature missing")
manifest_text = manifest_text.replace(old_signature, new_signature, 1)
old_cache_block = """        if (!forceRefresh && cachedManifest != null) {
            return@withContext Result.success(cachedManifest!!)
        }

        try {"""
new_cache_block = """        if (!forceRefresh && cachedManifest != null) {
            return@withContext Result.success(cachedManifest!!)
        }

        val cacheFile = context?.let { File(it.filesDir, "bl_mojang_version_manifest_v2.json") }
        if (!forceRefresh && cacheFile?.isFile == true) {
            try {
                val cached = gson.fromJson(cacheFile.readText(Charsets.UTF_8), VersionManifest::class.java)
                if (cached != null && cached.versions.isNotEmpty()) {
                    cachedManifest = cached
                    return@withContext Result.success(cached)
                }
            } catch (_: Exception) {
                try { cacheFile.delete() } catch (_: Exception) {}
            }
        }
        if (cacheOnly) {
            return@withContext Result.failure(IllegalStateException("Minecraft version cache is empty"))
        }

        try {"""
if old_cache_block not in manifest_text:
    raise SystemExit("Mojang manifest cache block anchor missing")
manifest_text = manifest_text.replace(old_cache_block, new_cache_block, 1)
old_parse = """            val manifest = gson.fromJson(String(bytes, Charsets.UTF_8), VersionManifest::class.java)
            cachedManifest = manifest"""
new_parse = """            val json = String(bytes, Charsets.UTF_8)
            val manifest = gson.fromJson(json, VersionManifest::class.java)
            if (manifest != null && manifest.versions.isNotEmpty()) {
                try { cacheFile?.writeText(json, Charsets.UTF_8) } catch (_: Exception) {}
            }
            cachedManifest = manifest"""
if old_parse not in manifest_text:
    raise SystemExit("Mojang manifest parse anchor missing")
manifest_text = manifest_text.replace(old_parse, new_parse, 1)
manifest_path.write_text(manifest_text, encoding="utf-8")

main_activity = APP / "src/main/java/com/israadev/nuxlauncher/MainActivity.kt"
replace(
    main_activity,
    "import com.israadev.nuxlauncher.ui.screens.BLLaunchExperience\n",
    "import com.israadev.nuxlauncher.ui.screens.BLLaunchExperience\nimport com.israadev.nuxlauncher.ui.screens.BLBrandFont\nimport com.israadev.nuxlauncher.ui.components.BLSoundEffects\n",
    "BL font and sound imports"
)
replace(
    main_activity,
    "BLLaunchExperience { DashboardScreen() }",
    "BLBrandFont { BLLaunchExperience { DashboardScreen() } }",
    "BL Manrope font across all launcher overlays"
)
replace(
    main_activity,
    "        applySystemBars()\n        // Controller:",
    "        applySystemBars()\n        BLSoundEffects.initialize(applicationContext)\n        // Controller:",
    "initialize original BL click sound"
)
replace(
    main_activity,
    "        super.onResume()\n        applySystemBars()\n",
    """        super.onResume()
        applySystemBars()
        window.decorView.post {
            findViewById<android.view.ViewGroup>(android.R.id.content)
                ?.getChildAt(0)
                ?.let { BLSoundEffects.attach(it) }
        }
""",
    "attach non-blocking tap sound to Compose"
)
replace(
    main_activity,
    "        bgExecutor.shutdown()\n",
    "        bgExecutor.shutdown()\n        BLSoundEffects.release()\n",
    "release BL sound pool"
)

emoji_pattern = re.compile(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0E\uFE0F\u200D]")
for path in (APP / "src/main/java").rglob("*.kt"):
    old = path.read_text(encoding="utf-8")
    new = emoji_pattern.sub("", old)
    if new != old:
        path.write_text(new, encoding="utf-8")
for path in (APP / "src/main/res").rglob("*.xml"):
    try:
        old = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        continue
    new = emoji_pattern.sub("", old)
    if new != old:
        path.write_text(new, encoding="utf-8")
for path in (APP / "src/main/res").rglob("*.svg"):
    path.unlink(missing_ok=True)

print("BL-Client 0.5.8 full visual pass applied.")


# ---------------------------------------------------------------------------
# BL-Client 0.5.9: Russian-first interface, spotlight onboarding and low-motion UI.
# ---------------------------------------------------------------------------
bl_custom = ROOT / "BL-CLIENT-ANDROID"
bl_assets = bl_custom / "assets"
bl_ui = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens"
bl_components = APP / "src/main/java/com/israadev/nuxlauncher/ui/components"
bl_resources = APP / "src/main/res"
bl_i18n = APP / "src/main/java/com/israadev/nuxlauncher/ui/i18n"

# New BL-owned screen sources are copied into the real Android application module.
for source_name in ("BLHomeScene.kt", "BLLaunchExperience.kt", "BLDesignSystem.kt",
                    "BLInstalledVersions.kt", "BLSpotlightGuide.kt"):
    source = bl_custom / source_name
    if not source.is_file():
        raise SystemExit(f"Missing BL-Client source: {source}")
    shutil.copy2(source, bl_ui / source_name)

# Russian is now the primary language. The upstream English catalog is used as an
# intermediate source for strings that were originally written in Indonesian.
tr_source = bl_custom / "Tr.kt"
if not tr_source.is_file():
    raise SystemExit("BL-Client Russian translator is missing.")
shutil.copy2(tr_source, bl_i18n / "Tr.kt")

ru_source = bl_assets / "bl_ru_ui.tsv"
if not ru_source.is_file():
    raise SystemExit("BL-Client Russian phrase dictionary is missing.")
ru_target = APP / "src/main/assets/lang/ru/bl-client.tsv"
ru_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(ru_source, ru_target)
rotation_help_keys = {"TURN THE MODEL", "ROTATE 360°", "SWIPE TO ROTATE"}
ru_lines = ru_target.read_text(encoding="utf-8").splitlines()
ru_target.write_text(
    "\n".join(
        line for line in ru_lines
        if line.split("\t", 1)[0].strip().upper() not in rotation_help_keys
    ) + "\n",
    encoding="utf-8"
)

# Offer Russian first in the language picker, while retaining other language choices.
settings_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt"
replace(
    settings_screen,
    '        Tr.SYSTEM to "Ikuti sistem",\n        Tr.ID to "Bahasa Indonesia",',
    '        Tr.SYSTEM to "Язык телефона",\n        Tr.RU to "Русский",\n        Tr.ID to "Bahasa Indonesia",',
    "Russian language selection"
)
replace(
    settings_screen,
    'options = AmberStyle.entries.map { it.id to it.label },',
    'options = AmberStyle.entries.filter { it != AmberStyle.LIQUID }.map { it.id to it.label },',
    "remove expensive glass style from picker"
)

# The 3D Minecraft skin already has a Canvas renderer and drag-to-rotate handling.
# Give it a larger, dedicated display area in the Accounts section as well.
accounts_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/AccountsScreen.kt"
old_preview = """        // Pratinjau skin: gambar diam, tanpa animasi dan tanpa WebView supaya ringan
        Box(
            modifier = Modifier
                .weight(0.85f)
                .fillMaxHeight(),
            contentAlignment = Alignment.Center
        ) {
            AccountSkinPreview(
                account = account,
                modifier = Modifier.fillMaxSize()
            )
        }

        Column(
            modifier = Modifier
                .weight(1.2f)
                .fillMaxHeight()
        ) {"""
new_preview = """        // Minecraft skin model: true textured 3D Canvas, rotated by dragging left or right.
        Box(
            modifier = Modifier
                .weight(1.05f)
                .fillMaxHeight(),
            contentAlignment = Alignment.Center
        ) {
            AccountSkinPreview(
                account = account,
                modifier = Modifier.fillMaxSize(),
                scale = 1.08f
            )
            Text(
                text = "ПОВЕРНИ ПАЛЬЦЕМ · 360°",
                color = AmberUi.TextDim,
                fontSize = 8.sp,
                fontWeight = FontWeight.Bold,
                modifier = Modifier.align(Alignment.BottomCenter)
                    .clip(RoundedCornerShape(7.dp))
                    .background(Color(0xB5111216))
                    .padding(horizontal = 8.dp, vertical = 4.dp)
            )
        }

        Column(
            modifier = Modifier
                .weight(1.05f)
                .fillMaxHeight()
        ) {"""
if old_preview not in accounts_screen.read_text(encoding="utf-8"):
    raise SystemExit("Account 3D preview layout anchor not found")
replace(accounts_screen, old_preview, new_preview, "expand rotatable 3D account model")

# Force the light, monochrome theme for old saved settings too. Liquid Glass uses
# a continuously sampled blurred backdrop and is intentionally not offered anymore.
amber_ui = APP / "src/main/java/com/israadev/nuxlauncher/ui/theme/AmberUi.kt"
replace(
    amber_ui,
    'fun fromId(id: String?): AmberStyle = entries.firstOrNull { it.id == id } ?: DEFAULT',
    'fun fromId(id: String?): AmberStyle = DEFAULT',
    "force low-cost default UI style"
)

# Make new installs low-motion, then migrate existing BL-Client settings once.
# The opening splash and the spotlight tutorial retain short, deliberate animations.
launcher_settings = APP / "src/main/java/com/israadev/nuxlauncher/core/models/LauncherSettings.kt"
ls_text = launcher_settings.read_text(encoding="utf-8")
ls_text = ls_text.replace('val accentColor: String = "navy"', 'val accentColor: String = "white"')
ls_text = ls_text.replace('val uiAnimations: Boolean = true', 'val uiAnimations: Boolean = false')
launcher_settings.write_text(ls_text, encoding="utf-8")

main_activity = APP / "src/main/java/com/israadev/nuxlauncher/MainActivity.kt"
replace(
    main_activity,
    "        SettingsManager.enableDeferredWrites()",
    """        SettingsManager.enableDeferredWrites()
        val blMotionPrefs = getSharedPreferences("bl_client_ui", MODE_PRIVATE)
        if (!blMotionPrefs.getBoolean("low_motion_migration_059", false)) {
            val previousSettings = SettingsManager.settings.value
            if (previousSettings.uiAnimations) {
                SettingsManager.updateSettings(this, previousSettings.copy(uiAnimations = false))
            }
            blMotionPrefs.edit().putBoolean("low_motion_migration_059", true).apply()
        }""",
    "one-time low-motion migration"
)

# Keep the splash/spotlight motion, but remove persistent decorative motion and expensive blur.
# The shared BL home/section/splash components copied above contain no infinite transitions.
print("BL-Client 0.5.9 Russian-first UI and spotlight tutorial applied.")

# Keep one lightweight monochrome style selector instead of offering the GPU-heavy blur option.
settings_text = settings_screen.read_text(encoding="utf-8")
old_style_block = """                                SettingChoiceRow(
                                    title = "Gaya tampilan",
                                    desc = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                                        "Default memakai tema BL-Client sendiri. Liquid Glass memburamkan latar di belakang panel dan tombol."
                                    } else {
                                        "Liquid Glass butuh Android 12 ke atas, di HP ini otomatis memakai Default."
                                    },
                                    options = AmberStyle.entries.filter { it != AmberStyle.LIQUID }.map { it.id to it.label },
                                    selected = AmberStyle.fromId(uiStyleId).id,
                                    onSelect = {
                                        uiStyleId = it
                                        AmberUi.setStyle(it)
                                        commitSettings()
                                    }
                                )"""
new_style_block = """                                SettingRowText(
                                    title = "Стиль интерфейса",
                                    desc = "Используется лёгкая чёрно-белая тема без размытия фона. Это снижает нагрузку на телефон."
                                )"""
if old_style_block not in settings_text:
    raise SystemExit("BL-Client style selector source block not found")
settings_text = settings_text.replace(old_style_block, new_style_block, 1)
settings_screen.write_text(settings_text, encoding="utf-8")

# Give the 0.5.9 visual build its own log marker for reproducible CI diagnostics.
print("BL-Client 0.5.9 Russian-first UI and spotlight tutorial applied.")


# ---------------------------------------------------------------------------
# BL-Client 0.6.0: replace the mobile tab strip with a real desktop-style shell.
# All original launch/install/account/mod/renderer logic remains wired below it.
# ---------------------------------------------------------------------------
bl_chrome_source = ROOT / "BL-CLIENT-ANDROID/BLLauncherChrome.kt"
if not bl_chrome_source.is_file():
    raise SystemExit("BL-Client desktop navigation source is missing.")
shutil.copy2(
    bl_chrome_source,
    APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/BLLauncherChrome.kt"
)

dashboard = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/DashboardScreen.kt"
dashboard_text = dashboard.read_text(encoding="utf-8")
gui_block = """    if (currentTab == "gui_editor") {
        CustomGuiEditorScreen(
            onNavigateBack = { currentTab = "settings" },
            modifier = Modifier.fillMaxSize()
        )
    } else {"""
gui_replacement = """    val (leftInset, rightInset) = rememberCameraSideInsets()
    val blRailWidth = blLauncherSidebarWidth(LocalConfiguration.current.screenWidthDp)

    if (currentTab == "gui_editor") {
        Box(Modifier.fillMaxSize()) {
            CustomGuiEditorScreen(
                onNavigateBack = { currentTab = "settings" },
                modifier = Modifier.fillMaxSize()
                    .padding(start = leftInset + blRailWidth, end = rightInset)
            )
            BLLauncherSidebar(
                currentTab = currentTab,
                width = blRailWidth,
                modifier = Modifier.align(Alignment.CenterStart).padding(start = leftInset),
                onNavigate = { currentTab = it }
            )
        }
    } else {"""
if gui_block not in dashboard_text:
    raise SystemExit("BL-Client dashboard editor route anchor not found")
dashboard_text = dashboard_text.replace(gui_block, gui_replacement, 1)
dashboard_text = dashboard_text.replace(
    "        val (leftInset, rightInset) = rememberCameraSideInsets()",
    "        // Insets are shared with the persistent BL navigation rail.",
    1
)
dashboard_text = dashboard_text.replace(
    ".padding(start = leftInset, end = rightInset)",
    ".padding(start = leftInset + blRailWidth, end = rightInset)",
    1
)
dashboard_text = dashboard_text.replace(
    "        when (currentTab) {",
    "        when (currentTab) {",
    1
)
# The old DesktopScreen is not the launcher home anymore. Keep its source intact for history,
# but always render the BL-owned home screen in the public build.
dashboard_text = dashboard_text.replace(
    "if (launcherSettings.desktopMode) {",
    "if (false) {",
    1
)
dashboard_text = dashboard_text.replace(
    "startInset = leftInset,",
    "startInset = leftInset + blRailWidth,",
)
sidebar_anchor = """            }

            // Beberapa partikel efek di atas UI"""
sidebar_insert = """            }

            BLLauncherSidebar(
                currentTab = currentTab,
                width = blRailWidth,
                modifier = Modifier.align(Alignment.CenterStart).padding(start = leftInset),
                onNavigate = { route ->
                    when (route) {
                        "mods" -> {
                            modsInitialType = "mods"
                            modsBackTab = "home"
                            currentTab = "mods"
                        }
                        "instance_content" -> currentTab = "instance_content"
                        else -> currentTab = route
                    }
                }
            )

            // Beberapa partikel efek di atas UI"""
if sidebar_anchor not in dashboard_text:
    raise SystemExit("BL-Client dashboard sidebar insertion point not found")
dashboard_text = dashboard_text.replace(sidebar_anchor, sidebar_insert, 1)

# Remove the duplicate mobile bottom-tab row; global navigation is now the fixed PC-style rail.
dashboard.write_text(dashboard_text, encoding="utf-8")

home_scene = bl_custom / "BLHomeScene.kt"
home_text = home_scene.read_text(encoding="utf-8")
old_home_nav = "                BLNavigationBar(onNavigate = onNavigate, compact = compact)"
if old_home_nav in home_text:
    home_text = home_text.replace(
        old_home_nav,
        """                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text("BL-CLIENT  /  MINECRAFT JAVA", color = BLMuted,
                        fontSize = 8.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.2.sp)
                    Spacer(Modifier.weight(1f))
                    Text("0.6.0", color = BLMuted, fontSize = 8.sp, fontWeight = FontWeight.Bold)
                }""",
        1
    )
# BL-Client's portrait home screen owns its footer and does not use the removed legacy nav row.
home_scene.write_text(home_text, encoding="utf-8")

# Make game screenshots and their dark treatment the default visual language on content pages.
design = bl_custom / "BLDesignSystem.kt"
design_text = design.read_text(encoding="utf-8")
design_text = design_text.replace(".height(72.dp)", ".height(88.dp)", 1)
design_text = design_text.replace("RoundedCornerShape(15.dp)", "RoundedCornerShape(10.dp)")
design.write_text(design_text, encoding="utf-8")

# Keep the visual identity consistent in the control editor's confirmation UI.
editor = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/CustomGuiEditorScreen.kt"
editor_text = editor.read_text(encoding="utf-8")
editor_text = editor_text.replace("Color(0xFFFFD60A)", "Color(0xFFE7E9ED)")
editor_text = editor_text.replace("Color(0xFFC62828)", "Color(0xFF3A3F47)")
editor_text = editor_text.replace("Reset Layout GUI?", "СБРОСИТЬ РАСКЛАДКУ?")
editor_text = editor_text.replace(
    "Semua posisi tombol dan kustomisasi akan dikembalikan ke tata letak awal standar AmberLauncher.",
    "Все позиции кнопок и настройки вернутся к стандартной раскладке BL-Client."
)
editor_text = editor_text.replace("Layout direset ke standar", "Раскладка BL-Client восстановлена")
editor.write_text(editor_text, encoding="utf-8")

# Disable decorative seasonal overlays in the launcher UI: keep the interface clean and static.
dashboard_text = dashboard.read_text(encoding="utf-8")
dashboard_text = dashboard_text.replace(
    "if (launcherSettings.snowEnabled) {",
    "if (false && launcherSettings.snowEnabled) {"
)
dashboard_text = dashboard_text.replace(
    "if (christmasDecor) {",
    "if (false && christmasDecor) {"
)
dashboard.write_text(dashboard_text, encoding="utf-8")

print("BL-Client 0.6.0 desktop-style shell and navigation applied.")


# ---------------------------------------------------------------------------
# BL-Client Android landscape polish: one navigation surface per section.
# Runs from the pinned upstream tree at build time; all existing handlers/data remain.
# ---------------------------------------------------------------------------
accounts_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/AccountsScreen.kt"
accounts_text = accounts_screen.read_text(encoding="utf-8")
accounts_header = """        BLSectionHeader(
            title = "АККАУНТЫ",
            subtitle = "Профили, авторизация и оформление персонажа"
        )"""
accounts_header_action = """        BLSectionHeader(
            title = "АККАУНТЫ",
            subtitle = "Профили, авторизация и оформление персонажа",
            actionLabel = "ДОБАВИТЬ АККАУНТ",
            onAction = { showAddAccountDialog = true }
        )"""
if accounts_header in accounts_text:
    accounts_text = accounts_text.replace(accounts_header, accounts_header_action, 1)
account_nav_start = "        // Baris atas: navigasi di kiri, tambah akun di kanan"
account_nav_end = "        if (accounts.isEmpty())"
if account_nav_start in accounts_text:
    start = accounts_text.index(account_nav_start)
    end = accounts_text.index(account_nav_end, start)
    accounts_text = accounts_text[:start] + accounts_text[end:]
elif "onAction = { showAddAccountDialog = true }" not in accounts_text:
    raise SystemExit("BL-Client account navigation cleanup anchor missing")
accounts_screen.write_text(accounts_text, encoding="utf-8")

mods_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/ModsScreen.kt"
mods_text = mods_screen.read_text(encoding="utf-8")
mods_nav_start = """            AmberNavPill(
                active = "mods","""
mods_nav_end = """            if (mainMode == "browse") {"""
if mods_nav_start in mods_text:
    start = mods_text.index(mods_nav_start)
    end = mods_text.index(mods_nav_end, start)
    mods_text = mods_text[:start] + mods_text[end:]
elif 'active = "mods",' in mods_text:
    raise SystemExit("BL-Client mods navigation cleanup could not safely identify its end")
mods_screen.write_text(mods_text, encoding="utf-8")

settings_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt"
settings_text = settings_screen.read_text(encoding="utf-8")
settings_nav_start = """                AmberNavPill(
                    active = "settings","""
settings_nav_end = """                Spacer(modifier = Modifier.weight(1f))"""
if settings_nav_start in settings_text:
    start = settings_text.index(settings_nav_start)
    end = settings_text.index(settings_nav_end, start)
    settings_text = settings_text[:start] + settings_text[end:]
elif 'active = "settings",' in settings_text:
    raise SystemExit("BL-Client settings navigation cleanup could not safely identify its end")
settings_screen.write_text(settings_text, encoding="utf-8")

print("BL-Client Android landscape navigation and section chrome applied.")


# ---------------------------------------------------------------------------
# BL-Client 0.7.0: portrait-first Android shell and dedicated versions page.
# ---------------------------------------------------------------------------
manifest_path = APP / "src/main/AndroidManifest.xml"
manifest_text = manifest_path.read_text(encoding="utf-8")
manifest_text, main_count = re.subn(
    r'(<activity\s+android:name="\.MainActivity"[\s\S]*?android:screenOrientation=")[^"]+(")',
    r'\1sensorLandscape\2',
    manifest_text,
    count=1
)
if main_count != 1:
    raise SystemExit("BL-Client landscape MainActivity orientation anchor not found")
# The launcher shell and Minecraft both use landscape orientation.
manifest_text, game_count = re.subn(
    r'(<activity\s+android:name="\.GameActivity"[\s\S]*?android:screenOrientation=")[^"]+(")',
    r'\1sensorLandscape\2',
    manifest_text,
    count=1
)
if game_count != 1:
    raise SystemExit("BL-Client landscape GameActivity orientation anchor not found")
manifest_path.write_text(manifest_text, encoding="utf-8")

dashboard = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/DashboardScreen.kt"
dashboard_text = dashboard.read_text(encoding="utf-8")

# Keep the entire screen width on a phone. The navigation surface is bottom-anchored.
dashboard_text = dashboard_text.replace(
    "modifier = Modifier.align(Alignment.CenterStart).padding(start = leftInset),",
    "modifier = Modifier.align(Alignment.BottomCenter),"
)
dashboard_text = dashboard_text.replace(
    ".padding(start = leftInset + blRailWidth, end = rightInset)",
    ".padding(start = leftInset, end = rightInset, bottom = 76.dp)"
)
# The Home scene shares the same safe bottom inset as every other tab.
home_anchor = dashboard_text.find("BLHomeScene(")
if home_anchor < 0:
    raise SystemExit("BL-Client home scene anchor missing during mobile conversion")
home_modifier = dashboard_text.find("modifier = Modifier.fillMaxSize()", home_anchor)
if home_modifier < 0:
    raise SystemExit("BL-Client home modifier anchor missing during mobile conversion")
dashboard_text = (
    dashboard_text[:home_modifier]
    + "modifier = Modifier.fillMaxSize().padding(bottom = 76.dp)"
    + dashboard_text[home_modifier + len("modifier = Modifier.fillMaxSize()"):]
)

# Replace the old section route with the BL-owned installed-versions page.
versions_anchor = '                            "create_instance" -> CreateInstanceScreen('
versions_route = """                            "versions" -> BLVersionsPage(
                                instances = instances,
                                selectedId = selectedInstance?.id,
                                onSelect = { inst ->
                                    InstanceManager.selectInstance(inst)
                                    currentTab = "home"
                                },
                                onCreate = { currentTab = "create_instance" },
                                onEdit = { inst ->
                                    InstanceManager.selectInstance(inst)
                                    showEditInstanceDialog = true
                                },
                                onPlay = { inst ->
                                    InstanceManager.selectInstance(inst)
                                    startInstance(inst)
                                },
                                onDelete = { inst -> instanceToDelete = inst },
                                modifier = Modifier.fillMaxSize()
                            )
                            "create_instance" -> CreateInstanceScreen("""
if versions_anchor not in dashboard_text:
    raise SystemExit("BL-Client versions route insertion point missing")
dashboard_text = dashboard_text.replace(versions_anchor, versions_route, 1)

# LB/RB gamepad navigation follows the same mobile tabs.
dashboard_text = dashboard_text.replace(
    "val ids = NUX_NAV_ITEMS.map { it.id }",
    'val ids = listOf("home", "versions", "accounts", "mods", "settings")'
)
dashboard.write_text(dashboard_text, encoding="utf-8")

# Keep the visual in-game panel aligned with BL-Client's monochrome mobile design and Russian labels.
game_menu = APP / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/GameMenuSheet.kt"
game_menu_text = game_menu.read_text(encoding="utf-8")
for old, new in (
    ('HOME("Utama", "home")', 'HOME("Главная", "home")'),
    ('DISPLAY("Tampilan", "eye")', 'DISPLAY("Экран", "eye")'),
    ('CONTROLS("Kontrol", "sliders")', 'CONTROLS("Управление", "sliders")'),
    ('GYRO("Gyro", "target")', 'GYRO("Гироскоп", "target")'),
    ('RECORD("Rekam", "record")', 'RECORD("Запись", "record")'),
):
    if old not in game_menu_text:
        raise SystemExit(f"BL-Client in-game menu label not found: {old}")
    game_menu_text = game_menu_text.replace(old, new, 1)
game_menu.write_text(game_menu_text, encoding="utf-8")

print("BL-Client 0.7.0 portrait mobile shell, versions screen and Russian in-game menu applied.")


# ---------------------------------------------------------------------------
# BL-Client required monochrome texture pack: bundle, verify, repair and force-enable.
# ---------------------------------------------------------------------------
pack_source = ROOT / "BL-CLIENT-ANDROID/assets/BL-Client-Required-Pack.zip.b64"
pack_encoded = pack_source.read_text(encoding="ascii").strip()
pack_bytes = base64.b64decode(pack_encoded, validate=True)
pack_sha256 = hashlib.sha256(pack_bytes).hexdigest()
if pack_sha256 != "dd805a900a60623ae920be0014bb6b4b85ccaaa0c6e3184e4bec22af93ea4080":
    raise SystemExit(f"BL-Client required pack checksum mismatch: {pack_sha256}")
pack_asset_dir = APP / "src/main/assets"
pack_asset_dir.mkdir(parents=True, exist_ok=True)
(APP / "src/main/assets/bl_required_pack.zip").write_bytes(pack_bytes)

# Compile the repair/activation manager into the actual Android app.
pack_manager_source = ROOT / "BL-CLIENT-ANDROID/BLRequiredResourcePack.kt"
if not pack_manager_source.is_file():
    raise SystemExit("BL-Client required resource pack manager source is missing.")
pack_manager_target = APP / "src/main/java/com/israadev/nuxlauncher/core/resourcepack"
pack_manager_target.mkdir(parents=True, exist_ok=True)
shutil.copy2(pack_manager_source, pack_manager_target / "BLRequiredResourcePack.kt")

# Gate every Java game start on an integrity-checked and enabled copy of the pack.
dashboard = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/DashboardScreen.kt"
dashboard_text = dashboard.read_text(encoding="utf-8")
helper_import = "import com.israadev.nuxlauncher.core.resourcepack.BLRequiredResourcePack"
if helper_import not in dashboard_text:
    dashboard_text = dashboard_text.replace(
        "package com.israadev.nuxlauncher.ui.screens",
        "package com.israadev.nuxlauncher.ui.screens\n\n" + helper_import,
        1
    )
old_signature = "    fun startInstance(inst: Instance) {"
new_signature = "    fun startInstance(inst: Instance, requiredPackVerified: Boolean = false) {"
if old_signature not in dashboard_text:
    raise SystemExit("BL-Client Java game start anchor not found")
dashboard_text = dashboard_text.replace(old_signature, new_signature, 1)
pack_gate_anchor = "        val isFullyDownloaded = inst.isDownloaded && InstanceManager.isInstanceDownloaded(context, inst)"
pack_gate = """        if (!requiredPackVerified) {
            val appContext = context.applicationContext
            scope.launch {
                val result = withContext(Dispatchers.IO) {
                    BLRequiredResourcePack.ensureInstalled(
                        appContext,
                        InstanceManager.getInstanceGameDir(appContext, inst)
                    )
                }
                if (result.isSuccess) {
                    startInstance(inst, requiredPackVerified = true)
                } else {
                    Toast.makeText(
                        appContext,
                        "Minecraft не запущен: обязательный набор текстур не готов. " +
                            (result.exceptionOrNull()?.localizedMessage ?: "Проверка не пройдена."),
                        Toast.LENGTH_LONG
                    ).show()
                }
            }
            return
        }

"""
if dashboard_text.count(pack_gate_anchor) != 1:
    raise SystemExit("BL-Client required pack launch gate insertion point not unique")
dashboard_text = dashboard_text.replace(pack_gate_anchor, pack_gate + pack_gate_anchor, 1)
dashboard.write_text(dashboard_text, encoding="utf-8")

print("BL-Client required monochrome resource pack bundled and launch-gated with SHA-256 verification.")


# ---------------------------------------------------------------------------
# BL-Client mobile page pass: portrait account profile, compact settings categories,
# and a centered in-game panel rather than the inherited edge-side sheet.
# ---------------------------------------------------------------------------
accounts_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/AccountsScreen.kt"
accounts_text = accounts_screen.read_text(encoding="utf-8")

# A portrait profile is stacked: the 3D skin preview first, then account details.
detail_start = accounts_text.index("private fun AccountDetailCard(")
detail_end = accounts_text.index("/** Satu baris info", detail_start)
detail_block = accounts_text[detail_start:detail_end]
detail_block = detail_block.replace(
    "    Row(\n        modifier = modifier",
    "    Column(\n        modifier = modifier",
    1
)
detail_block = detail_block.replace(
    "        horizontalArrangement = Arrangement.spacedBy(12.dp)",
    "        verticalArrangement = Arrangement.spacedBy(8.dp)",
    1
)
detail_block = detail_block.replace(
    ".weight(1.05f)\n                .fillMaxHeight(),",
    ".fillMaxWidth()\n                .height(180.dp),",
    1
)
detail_block = detail_block.replace(
    ".weight(1.05f)\n                .fillMaxHeight()",
    ".fillMaxWidth()\n                .wrapContentHeight()",
    1
)
detail_block = detail_block.replace(
    "Spacer(modifier = Modifier.weight(1f))",
    "Spacer(modifier = Modifier.height(8.dp))",
    1
)
accounts_text = accounts_text[:detail_start] + detail_block + accounts_text[detail_end:]

# Put the active 3D profile above the scrollable account list instead of squeezing both into columns.
accounts_else_start = """        } else {
            Row(
                modifier = Modifier
                    .weight(1f)
                    .fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(12.dp)
            ) {"""
accounts_else_end = """        }
    }

    // DIALOG: SKIN & JUBAH"""
if accounts_else_start not in accounts_text:
    raise SystemExit("BL-Client portrait accounts container anchor not found")
start = accounts_text.index(accounts_else_start)
end = accounts_text.index(accounts_else_end, start)
new_accounts_body = """        } else {
            Column(
                modifier = Modifier.weight(1f).fillMaxWidth(),
                verticalArrangement = Arrangement.spacedBy(9.dp)
            ) {
                val acc = currentAccount
                if (acc != null) {
                    AccountDetailCard(
                        account = acc,
                        refreshing = refreshing,
                        onEdit = { openWardrobe(acc) },
                        onOpenSkin = { openWardrobe(acc) },
                        onRefresh = {
                            val accType = acc.safeAccountType
                            if (accType != "microsoft" && accType != "elyby") return@AccountDetailCard
                            coroutineScope.launch {
                                refreshing = true
                                val refreshResult = if (accType == "elyby") {
                                    ElyByAuthService.refreshElyByAccount(acc)
                                } else {
                                    MicrosoftAuthService.refreshMicrosoftAccount(acc)
                                }
                                refreshResult
                                    .onSuccess { fresh ->
                                        AccountManager.updateAccount(context, fresh)
                                        if (accType == "microsoft") SkinUtils.refreshMojangTextures(fresh.uuid)
                                        Toast.makeText(context, "Авторизация обновлена", Toast.LENGTH_SHORT).show()
                                    }
                                    .onFailure { e ->
                                        Toast.makeText(
                                            context,
                                            e.message ?: "Не удалось обновить авторизацию",
                                            Toast.LENGTH_LONG
                                        ).show()
                                    }
                                refreshing = false
                            }
                        },
                        onDelete = { accountToDelete = acc },
                        modifier = Modifier.fillMaxWidth().height(340.dp)
                    )
                }
                Text(
                    "АККАУНТЫ",
                    color = AmberUi.Text,
                    fontWeight = FontWeight.Bold,
                    fontSize = 12.sp,
                    letterSpacing = 1.sp
                )
                LazyColumn(
                    modifier = Modifier.weight(1f).fillMaxWidth(),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                    contentPadding = PaddingValues(bottom = 10.dp)
                ) {
                    items(accounts, key = { it.id }) { item ->
                        AccountListCard(
                            account = item,
                            isCurrent = item.id == currentAccount?.id,
                            onClick = { AccountManager.selectAccount(item) }
                        )
                    }
                }
            }
        }
    }

    // DIALOG: SKIN & JUBAH"""
accounts_text = accounts_text[:start] + new_accounts_body + accounts_text[end + len(accounts_else_end):]
accounts_screen.write_text(accounts_text, encoding="utf-8")

# Settings categories become horizontal chips for all portrait screens, never a left desktop rail.
settings_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt"
settings_text = settings_screen.read_text(encoding="utf-8")
if "val chipNav = embedded && compactNav" not in settings_text:
    raise SystemExit("BL-Client mobile settings navigation anchor not found")
settings_text = settings_text.replace("val chipNav = embedded && compactNav", "val chipNav = false", 1)
settings_text = settings_text.replace('Triple(0, "Game", Icons.Outlined.ViewInAr)', 'Triple(0, "Игра", Icons.Outlined.ViewInAr)')
settings_text = settings_text.replace('Triple(1, "Kontrol", Icons.Outlined.SportsEsports)', 'Triple(1, "Управление", Icons.Outlined.SportsEsports)')
settings_text = settings_text.replace('Triple(2, "Tampilan", Icons.Outlined.Image)', 'Triple(2, "Графика и интерфейс", Icons.Outlined.Image)')
settings_text = settings_text.replace('Triple(3, "Tentang", Icons.Outlined.Info)', 'Triple(3, "О клиенте", Icons.Outlined.Info)')
settings_text = settings_text.replace('            Triple(4, "Rust", Icons.Outlined.Memory),\n', '')
for old, new in (
    ('Icons.Outlined.Speed to "Performa"', 'Icons.Outlined.Speed to "Производительность"'),
    ('Icons.Outlined.Layers to "Grafis"', 'Icons.Outlined.Layers to "Графика"'),
    ('Icons.Outlined.Videocam to "Rekam & Streamer"', 'Icons.Outlined.Videocam to "Запись и стрим"'),
    ('Icons.Outlined.Tune to "Lanjutan"', 'Icons.Outlined.Tune to "Дополнительно"'),
    ('Icons.Outlined.TouchApp to "Sentuh"', 'Icons.Outlined.TouchApp to "Сенсор"'),
    ('Icons.Outlined.Keyboard to "Keyboard & mouse"', 'Icons.Outlined.Keyboard to "Клавиатура и мышь"'),
    ('Icons.Outlined.Gamepad to "Controller"', 'Icons.Outlined.Gamepad to "Геймпад"'),
    ('Icons.Outlined.Settings to "Umum"', 'Icons.Outlined.Settings to "Общие"'),
    ('Icons.Outlined.Palette to "Warna & gaya"', 'Icons.Outlined.Palette to "Внешний вид"'),
    ('Icons.Outlined.Image to "Latar & efek"', 'Icons.Outlined.Image to "Фон и эффекты"')
):
    settings_text = settings_text.replace(old, new)
settings_text = settings_text.replace(
    '                        if (searching || section == 4) {',
    '                        if (false) {',
    1
)
settings_screen.write_text(settings_text, encoding="utf-8")

# The in-game menu is a centered BL surface with rounded corners, leaving visible gameplay around it.
game_menu = APP / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/GameMenuSheet.kt"
game_menu_text = game_menu.read_text(encoding="utf-8")
def patch_game_menu(old, new, label):
    global game_menu_text
    if old not in game_menu_text:
        raise SystemExit(f"BL-Client in-game layout anchor missing: {label}")
    game_menu_text = game_menu_text.replace(old, new, 1)

patch_game_menu(
    "val panelShape = RoundedCornerShape(topStart = 24.dp, bottomStart = 24.dp)",
    "val panelShape = RoundedCornerShape(24.dp)",
    "rounded centered panel"
)
patch_game_menu(
    "            contentAlignment = Alignment.CenterEnd",
    "            contentAlignment = Alignment.Center",
    "center game menu"
)
patch_game_menu(
    "                    .fillMaxHeight()\n                    // fractionWidthCapped: pecahan lebar layar tetapi paling lebar 380dp (lihat penjelasannya).\n                    .fractionWidthCapped(0.56f, 380.dp)",
    "                    .fillMaxHeight(0.92f)\n                    .fractionWidthCapped(0.72f, 520.dp)",
    "mobile in-game panel dimensions"
)
patch_game_menu(
    "WindowInsets.displayCutout.only(WindowInsetsSides.End + WindowInsetsSides.Vertical)",
    "WindowInsets.displayCutout.only(WindowInsetsSides.Horizontal + WindowInsetsSides.Vertical)",
    "centered panel safe insets"
)
patch_game_menu(
    'text = "Menu",',
    'text = "МЕНЮ BL-CLIENT",',
    "BL in-game menu title"
)
game_menu.write_text(game_menu_text, encoding="utf-8")

print("BL-Client portrait account page, chip-based settings and centered in-game menu applied.")


# ---------------------------------------------------------------------------
# BL-Client 0.7.0 — full portrait navigation for creation and content screens,
# strictly monochrome controls/HUD, and removal of non-product display modes.
# ---------------------------------------------------------------------------

# Account screen: use a real portrait stack for the 3D model and account details.
accounts_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/AccountsScreen.kt"
accounts_text = accounts_screen.read_text(encoding="utf-8")
detail_start = accounts_text.index("private fun AccountDetailCard(")
detail_end = accounts_text.index("/** Satu baris info", detail_start)
detail_block = accounts_text[detail_start:detail_end]
detail_block = detail_block.replace(
    ".weight(0.85f)\n                .fillMaxHeight(),",
    ".fillMaxWidth()\n                .height(180.dp),",
    1
)
detail_block = detail_block.replace(
    ".weight(1.2f)\n                .fillMaxHeight()",
    ".fillMaxWidth()\n                .wrapContentHeight()",
    1
)
accounts_text = accounts_text[:detail_start] + detail_block + accounts_text[detail_end:]
accounts_screen.write_text(accounts_text, encoding="utf-8")

# Create-version page: turn the old left loader rail into a horizontal chip row on portrait phones.
create_instance = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/CreateInstanceScreen.kt"
ci_text = create_instance.read_text(encoding="utf-8")
ci_parent = """        Row(
            modifier = Modifier
                .fillMaxWidth()
                .weight(1f),
            horizontalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Column(
                modifier = Modifier
                    .width(148.dp)
                    .fillMaxHeight()
                    .verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(7.dp)
            ) {"""
ci_mobile_parent = """        Column(
            modifier = Modifier.fillMaxWidth().weight(1f),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(7.dp)
            ) {"""
if ci_parent not in ci_text:
    raise SystemExit("BL-Client mobile loader-picker conversion anchor missing")
ci_text = ci_text.replace(ci_parent, ci_mobile_parent, 1)
ci_loader_old = """                CI_LOADERS.forEach { loader ->
                    val glyph: (@Composable () -> Unit)? =
                        if (hasLoaderGlyph(loader.id)) ({ LoaderGlyph(loader.id, Modifier.size(22.dp)) }) else null
                    AmberSideItem(
                        icon = loader.icon,
                        leading = glyph,
                        label = loader.label,
                        selected = selectedLoader == loader.id,
                        onClick = {
                            if (selectedLoader != loader.id) {
                                selectedLoader = loader.id
                                // Versi sebelumnya belum tentu didukung loader baru: pilih ulang. Mesin Rust
                                // hanya punya satu versi, jadi langsung terpilih.
                                selectedVersion = if (loader.id == StarlingEngine.LOADER_ID) {
                                    StarlingEngine.SUPPORTED_MC_VERSION
                                } else {
                                    null
                                }
                                expanded = false
                                scope.launch { listState.scrollToItem(0) }
                            }
                        }
                    )
                }
            }

            Column("""
ci_loader_new = """                CI_LOADERS.forEach { loader ->
                    val selected = selectedLoader == loader.id
                    val glyph: (@Composable () -> Unit)? =
                        if (hasLoaderGlyph(loader.id)) ({ LoaderGlyph(loader.id, Modifier.size(17.dp)) }) else null
                    Row(
                        modifier = Modifier
                            .clip(RoundedCornerShape(12.dp))
                            .background(if (selected) Color(0xFF292D33) else Color(0xFF14171C))
                            .border(
                                1.dp,
                                if (selected) Color(0xFFE7E9ED) else Color(0xFF30343B),
                                RoundedCornerShape(12.dp)
                            )
                            .clickable {
                                if (selectedLoader != loader.id) {
                                    selectedLoader = loader.id
                                    selectedVersion = if (loader.id == StarlingEngine.LOADER_ID) {
                                        StarlingEngine.SUPPORTED_MC_VERSION
                                    } else {
                                        null
                                    }
                                    expanded = false
                                    scope.launch { listState.scrollToItem(0) }
                                }
                            }
                            .padding(horizontal = 12.dp, vertical = 10.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(7.dp)
                    ) {
                        if (glyph != null) glyph() else Icon(
                            loader.icon,
                            contentDescription = null,
                            tint = if (selected) Color.White else Color(0xFFADB3BD),
                            modifier = Modifier.size(17.dp)
                        )
                        Text(
                            loader.label,
                            color = if (selected) Color.White else Color(0xFFB5BBC4),
                            fontSize = 11.sp,
                            fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                            maxLines = 1
                        )
                    }
                }
            }

            Column("""
if ci_loader_old not in ci_text:
    raise SystemExit("BL-Client loader chip replacement block missing")
ci_text = ci_text.replace(ci_loader_old, ci_loader_new, 1)
ci_text = ci_text.replace(
    """    ) {
        // =========================================================================
        // BARIS ATAS: navigasi | ringkasan pilihan + nama instance + tombol Install""",
    """    ) {
        BLSectionHeader(
            title = "СОЗДАТЬ СБОРКУ",
            subtitle = "Выбери версию Minecraft и нужный загрузчик"
        )
        Spacer(Modifier.height(9.dp))
        // =========================================================================
        // BARIS ATAS: навигация, имя сборки и установка""",
    1
)
create_instance.write_text(ci_text, encoding="utf-8")

# Mods/content page: categories are scrollable chips above a full-width result list.
mods_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/ModsScreen.kt"
mods_text = mods_screen.read_text(encoding="utf-8")
mods_parent = """        Row(
            modifier = Modifier
                .fillMaxWidth()
                .weight(1f),
            horizontalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Column(
                modifier = Modifier
                    .width(148.dp)
                    .fillMaxHeight()
                    .verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(7.dp)
            ) {
                MODS_TYPE_ITEMS.filter { !rustEngine || HorizonContent.supports(it.first) || it.first == WorldInstaller.ITEM_TYPE }.forEach { (typeId, typeLabel, typeIcon) ->
                    AmberSideItem(
                        icon = typeIcon,
                        label = typeLabel,
                        selected = activeType == typeId,
                        onClick = {
                            activeTypeState = typeId
                            selectedCategory = "Semua"
                        }
                    )
                }
            }

            Column(
                modifier = Modifier
                    .weight(1f)
                    .fillMaxHeight()
            ) {"""
mods_mobile_parent = """        Column(
            modifier = Modifier.fillMaxWidth().weight(1f),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            LazyRow(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(7.dp),
                contentPadding = PaddingValues(vertical = 1.dp)
            ) {
                items(
                    MODS_TYPE_ITEMS.filter { !rustEngine || HorizonContent.supports(it.first) || it.first == WorldInstaller.ITEM_TYPE },
                    key = { it.first }
                ) { (typeId, typeLabel, typeIcon) ->
                    val selected = activeType == typeId
                    Row(
                        modifier = Modifier
                            .clip(RoundedCornerShape(12.dp))
                            .background(if (selected) Color(0xFF292D33) else Color(0xFF14171C))
                            .border(
                                1.dp,
                                if (selected) Color(0xFFE7E9ED) else Color(0xFF30343B),
                                RoundedCornerShape(12.dp)
                            )
                            .clickable {
                                activeTypeState = typeId
                                selectedCategory = "Semua"
                            }
                            .padding(horizontal = 11.dp, vertical = 9.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(6.dp)
                    ) {
                        Icon(
                            typeIcon,
                            contentDescription = null,
                            tint = if (selected) Color.White else Color(0xFFADB3BD),
                            modifier = Modifier.size(16.dp)
                        )
                        Text(
                            modsPlainLabel(typeLabel),
                            color = if (selected) Color.White else Color(0xFFB5BBC4),
                            fontSize = 10.sp,
                            fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                            maxLines = 1
                        )
                    }
                }
            }

            Column(
                modifier = Modifier.weight(1f).fillMaxWidth()
            ) {"""
if mods_parent not in mods_text:
    raise SystemExit("BL-Client mobile content-category conversion anchor missing")
mods_text = mods_text.replace(mods_parent, mods_mobile_parent, 1)
mods_screen.write_text(mods_text, encoding="utf-8")

# Keep the entire UI grayscale even when a previous build stored a user accent/tint preference.
amber_ui = APP / "src/main/java/com/israadev/nuxlauncher/ui/theme/AmberUi.kt"
amber_text = amber_ui.read_text(encoding="utf-8")
amber_text = amber_text.replace(
    "accentPreset = amberAccentFromId(id)",
    "accentPreset = AMBER_ACCENTS.first()"
)
amber_text = amber_text.replace(
    """        tintOn = on
        tintHue = hue.coerceIn(0, 359)
        tintTone = tone.coerceIn(0, 100)""",
    """        tintOn = false
        tintHue = 0
        tintTone = 0"""
)
amber_text = amber_text.replace("Color(0xFF2FDC7A)", "Color(0xFFD4D8DE)")
amber_text = amber_text.replace("Color(0xFFE5575A)", "Color(0xFFB8BDC5)")
amber_text = amber_text.replace("Color(0xD11B1720)", "Color(0xD1111418)")
amber_ui.write_text(amber_text, encoding="utf-8")

# In-game touch controls: white/grey idle/pressed states, no yellow highlights or saved colour tints.
control_skin = APP / "src/main/java/com/israadev/nuxlauncher/ui/control/ControlSkin.kt"
control_text = control_skin.read_text(encoding="utf-8")
control_text = control_text.replace("val Ink = Color(0xFF111111)", "val Ink = Color(0xFF08090B)")
control_text = control_text.replace("val Yellow = Color(0xFFFFD60A)", "val Yellow = Color(0xFFF4F5F7)")
control_text = control_text.replace("val YellowSoft = Color(0xFFFFE566)", "val YellowSoft = Color(0xFFB8BDC5)")
control_text = control_text.replace(
    "tint = if (b.isSystem) 0 else ControlLook.normalizeColor(b.color),",
    "tint = 0,"
)
control_skin.write_text(control_text, encoding="utf-8")

# The desktop workspace is not part of this Android product. Hide its switch and engine-only settings.
settings_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt"
settings_text = settings_screen.read_text(encoding="utf-8")
settings_text = re.sub(
    r'^\s*Triple\(4, "Rust", Icons\.Outlined\.Memory\),\s*\n',
    '',
    settings_text,
    flags=re.MULTILINE
)
settings_text = settings_text.replace(
    "if (searching || section == 4) {",
    "if (false && (searching || section == 4)) {"
)
settings_text = settings_text.replace(
    'SettingsGroup("Mode Desktop") {',
    'if (false) SettingsGroup("Mode Desktop") {'
)
settings_text = settings_text.replace(
    "Bahasa teks di launcher. Berlaku langsung tanpa memulai ulang.",
    "Язык интерфейса BL-Client. Применяется сразу, без перезапуска."
)
settings_text = settings_text.replace(
    "Menampilkan AmberLauncher beserta versi Minecraft dan loader",
    "Отображает BL-Client, версию Minecraft и загрузчик"
)
settings_text = settings_text.replace(
    "Perlihatkan aktivitas di launcher",
    "Показывать активность BL-Client"
)
settings_screen.write_text(settings_text, encoding="utf-8")

# Replace only Kotlin string literals; never alter identifiers, imports, or source paths.
for file_path in (
    APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/AccountsScreen.kt",
    APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/ModsScreen.kt",
    APP / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/AmberHelpDialog.kt",
):
    visible_text = file_path.read_text(encoding="utf-8")
    file_path.write_text(visible_text, encoding="utf-8")

print("BL-Client mobile screen layouts, monochrome theme/HUD and Android-only settings applied.")

# ---------------------------------------------------------------------------
# BL-Client 0.7.1: redesign the download/install progress surface for portrait phones.
# This is the actual Minecraft installation progress dialog, not the in-game loading screen.
# ---------------------------------------------------------------------------
download_dialog = APP / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/NuxDownloadProgressDialog.kt"
download_text = download_dialog.read_text(encoding="utf-8")
download_text = download_text.replace(
    "private val ProgressCardShape = RoundedCornerShape(30.dp)",
    "private val ProgressCardShape = RoundedCornerShape(24.dp)"
)
download_text = download_text.replace(
    "private val ProgressCardFill = Color(0xFF18171C)",
    "private val ProgressCardFill = Color(0xFF111318)"
)
# Always use a vertical composition on phones and narrow windows: progress first,
# then version/step details and a full-width cancel action.
download_text = download_text.replace(
    "val stacked = maxWidth < 440.dp && !compact",
    "val stacked = true"
)
download_text = download_text.replace(
    'text = "Mengunduh game",',
    'text = "ЗАГРУЗКА MINECRAFT",'
)
download_text = download_text.replace(
    'text = "Batal",',
    'text = "ОТМЕНИТЬ ЗАГРУЗКУ",'
)
download_text = download_text.replace(
    'message.ifBlank { "Menyiapkan file game..." }',
    'message.ifBlank { "Подготовка файлов Minecraft..." }'
)
download_text = download_text.replace(
    'horizontalArrangement = if (centered) Arrangement.Center else Arrangement.End',
    'horizontalArrangement = Arrangement.Center'
)
download_dialog.write_text(download_text, encoding="utf-8")

print("BL-Client 0.7.1 portrait download/install progress UI applied.")



# ---------------------------------------------------------------------------
# BL-Client 0.8.0 — full portrait UI pass, matte surfaces and legacy engine removal.
# ---------------------------------------------------------------------------

# Copy the product-owned screen implementations into the pinned launcher source.
for source_name, target_name in (
    ("BLHomeScene.kt", "ui/screens/BLHomeScene.kt"),
    ("BLDesignSystem.kt", "ui/screens/BLDesignSystem.kt"),
    ("BLLaunchExperience.kt", "ui/screens/BLLaunchExperience.kt"),
    ("BLInstalledVersions.kt", "ui/screens/BLInstalledVersions.kt"),
    ("BLLauncherChrome.kt", "ui/screens/BLLauncherChrome.kt"),
):
    source = ROOT / "BL-CLIENT-ANDROID" / source_name
    target = APP / "src/main/java/com/israadev/nuxlauncher" / target_name
    if not source.is_file():
        raise SystemExit(f"BL-Client UI source missing: {source}")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)

progress_source = ROOT / "BL-CLIENT-ANDROID/BLDownloadProgressDialog.kt"
progress_target = APP / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/NuxDownloadProgressDialog.kt"
if not progress_source.is_file():
    raise SystemExit(f"BL-Client download dialog source missing: {progress_source}")
shutil.copyfile(progress_source, progress_target)

# Monochrome Material 3 scheme: outlined controls remain white; filled controls use graphite.
main_activity = APP / "src/main/java/com/israadev/nuxlauncher/MainActivity.kt"
main_text = main_activity.read_text(encoding="utf-8")
dark_theme = """MaterialTheme(
                        colorScheme = androidx.compose.material3.darkColorScheme(
                            primary = androidx.compose.ui.graphics.Color(0xFFF0F2F5),
                            onPrimary = androidx.compose.ui.graphics.Color(0xFF090B0E),
                            secondary = androidx.compose.ui.graphics.Color(0xFFBEC5CE),
                            onSecondary = androidx.compose.ui.graphics.Color(0xFF11151A),
                            tertiary = androidx.compose.ui.graphics.Color(0xFF8F98A4),
                            onTertiary = androidx.compose.ui.graphics.Color(0xFF080A0D),
                            background = androidx.compose.ui.graphics.Color(0xFF080A0D),
                            onBackground = androidx.compose.ui.graphics.Color(0xFFF3F5F7),
                            surface = androidx.compose.ui.graphics.Color(0xFF14181E),
                            onSurface = androidx.compose.ui.graphics.Color(0xFFF3F5F7),
                            surfaceVariant = androidx.compose.ui.graphics.Color(0xFF222831),
                            onSurfaceVariant = androidx.compose.ui.graphics.Color(0xFFD8DDE4),
                            outline = androidx.compose.ui.graphics.Color(0xFF4A535F),
                            error = androidx.compose.ui.graphics.Color(0xFF68717D),
                            onError = androidx.compose.ui.graphics.Color.White
                        )
                    )"""
if "MaterialTheme {" not in main_text:
    raise SystemExit("BL-Client MaterialTheme root anchor missing")
main_activity.write_text(main_text.replace("MaterialTheme {", dark_theme + " {", 1), encoding="utf-8")

amber_theme = APP / "src/main/java/com/israadev/nuxlauncher/ui/theme/AmberTheme.kt"
amber_theme_text = amber_theme.read_text(encoding="utf-8")
amber_theme_text = amber_theme_text.replace("val Yellow = Color(0xFFF2F3F5)", "val Yellow = Color(0xFF353D47)")
amber_theme_text = amber_theme_text.replace("val YellowSoft = Color(0xFFFFFFFF)", "val YellowSoft = Color(0xFFD9DEE5)")
amber_theme_text = amber_theme_text.replace("val Danger = Color(0xFFB8BDC5)", "val Danger = Color(0xFF4A4247)")
amber_theme.write_text(amber_theme_text, encoding="utf-8")

amber_dialogs = APP / "src/main/java/com/israadev/nuxlauncher/ui/components/AmberDialogs.kt"
amber_dialogs_text = amber_dialogs.read_text(encoding="utf-8")
amber_dialogs_text = amber_dialogs_text.replace("AmberButtonStyle.Primary -> Amber.Yellow", "AmberButtonStyle.Primary -> Color(0xFF353D47)")
amber_dialogs_text = amber_dialogs_text.replace("AmberButtonStyle.Danger -> Amber.Danger", "AmberButtonStyle.Danger -> Color(0xFF4A4247)")
amber_dialogs_text = amber_dialogs_text.replace(
    "style == AmberButtonStyle.Ghost -> Amber.Text\n        else -> Amber.Ink",
    "style == AmberButtonStyle.Ghost -> Amber.Text\n        else -> Color.White"
)
amber_dialogs.write_text(amber_dialogs_text, encoding="utf-8")

amber_ui = APP / "src/main/java/com/israadev/nuxlauncher/ui/theme/AmberUi.kt"
amber_ui_text = amber_ui.read_text(encoding="utf-8")
amber_ui_text = amber_ui_text.replace("val Accent: Color get() = accentPreset.base",
                                      "val Accent: Color get() = Color(0xFF353D47)")
amber_ui_text = amber_ui_text.replace("val AccentBrush: Brush get() = accentPreset.brush",
                                      "val AccentBrush: Brush get() = androidx.compose.ui.graphics.SolidColor(Color(0xFF353D47))")
amber_ui_text = amber_ui_text.replace("val AccentEdge: Color get() = accentPreset.edge",
                                      "val AccentEdge: Color get() = Color(0xFF68727F)")
amber_ui_text = amber_ui_text.replace("val AccentDeep: Color get() = accentPreset.deep",
                                      "val AccentDeep: Color get() = Color(0xFF242A32)")
amber_ui.write_text(amber_ui_text, encoding="utf-8")

# Add explicit colors to every standard launcher button whose color is not already specified.
# The scanner balances Kotlin parentheses and handles strings/comments.
def bl_add_button_colors(source_text, composable_name, color_expression):
    token = composable_name + "("
    cursor = 0
    out = []
    while True:
        index = source_text.find(token, cursor)
        if index < 0:
            out.append(source_text[cursor:])
            break
        if index > 0 and (source_text[index - 1].isalnum() or source_text[index - 1] in "._"):
            out.append(source_text[cursor:index + len(token)])
            cursor = index + len(token)
            continue
        out.append(source_text[cursor:index])
        opening = index + len(composable_name)
        depth = 0
        quote = None
        triple = False
        escaped = False
        line_comment = False
        block_comment = False
        j = opening
        while j < len(source_text):
            ch = source_text[j]
            nxt = source_text[j + 1] if j + 1 < len(source_text) else ""
            if line_comment:
                if ch == "\n":
                    line_comment = False
            elif block_comment:
                if ch == "*" and nxt == "/":
                    block_comment = False
                    j += 1
            elif quote:
                if triple:
                    if source_text.startswith('"""', j):
                        quote = None
                        triple = False
                        j += 2
                elif escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == quote:
                    quote = None
            else:
                if ch == "/" and nxt == "/":
                    line_comment = True
                    j += 1
                elif ch == "/" and nxt == "*":
                    block_comment = True
                    j += 1
                elif ch == '"' and source_text.startswith('"""', j):
                    quote = '"'
                    triple = True
                    j += 2
                elif ch in ('"', "'"):
                    quote = ch
                elif ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        break
            j += 1
        if j >= len(source_text):
            out.append(source_text[index:])
            break
        args = source_text[opening + 1:j]
        if "colors" in args:
            out.append(source_text[index:j + 1])
        else:
            stripped = args.rstrip()
            separator = "" if not stripped else ("" if stripped.endswith(",") else ",")
            out.append(source_text[index:j] + separator + "\n        colors = " + color_expression + "\n    )")
        cursor = j + 1
    return "".join(out)

ui_root = APP / "src/main/java/com/israadev/nuxlauncher/ui"
skip_ui_files = {"GameMenuSheet.kt", "GameHud.kt", "GameActivity.kt", "ControlSkin.kt", "GameTouchControls.kt"}
button_files = list((ui_root / "screens").glob("*.kt")) + list((ui_root / "dialogs").glob("*.kt"))
for ui_file in button_files:
    if ui_file.name in skip_ui_files or ui_file.name == "NuxDownloadProgressDialog.kt":
        continue
    button_text = ui_file.read_text(encoding="utf-8")
    before = button_text
    button_text = bl_add_button_colors(
        button_text, "OutlinedButton",
        "androidx.compose.material3.ButtonDefaults.outlinedButtonColors(contentColor = androidx.compose.ui.graphics.Color.White)"
    )
    button_text = bl_add_button_colors(
        button_text, "Button",
        "androidx.compose.material3.ButtonDefaults.buttonColors(containerColor = androidx.compose.ui.graphics.Color(0xFF353D47), contentColor = androidx.compose.ui.graphics.Color.White)"
    )
    # A custom white-fill button must be converted too, not left as a bright rectangle.
    button_text = button_text.replace(
        "containerColor = Color.White, contentColor = Color.Black",
        "containerColor = Color(0xFF353D47), contentColor = Color.White"
    )
    button_text = button_text.replace(
        "containerColor = NuxColors.Yellow, contentColor = NuxColors.Ink",
        "containerColor = Color(0xFF353D47), contentColor = Color.White"
    )
    button_text = button_text.replace(
        "containerColor = Amber.Yellow, contentColor = Amber.Ink",
        "containerColor = Color(0xFF353D47), contentColor = Color.White"
    )
    button_text = re.sub(
        r'(containerColor\s*=\s*AmberUi\.Accent\s*,\s*contentColor\s*=\s*)AmberUi\.Ink',
        r'\1androidx.compose.ui.graphics.Color.White',
        button_text
    )
    if button_text != before:
        ui_file.write_text(button_text, encoding="utf-8")

# Remove the rotatable skin model from the account detail card; preserve all account actions.
accounts_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/AccountsScreen.kt"
accounts_text = accounts_screen.read_text(encoding="utf-8")
dstart = accounts_text.index("private fun AccountDetailCard(")
dend = accounts_text.index("/** Satu baris info", dstart)
detail = accounts_text[dstart:dend]
pstart = detail.find("        // Pratinjau skin:")
if pstart >= 0:
    info_col = detail.find("        Column(\n            modifier = Modifier", pstart)
    if info_col < 0:
        raise SystemExit("BL-Client account model removal anchor missing")
    detail = detail[:pstart] + detail[info_col:]
accounts_text = accounts_text[:dstart] + detail + accounts_text[dend:]
accounts_text = accounts_text.replace("modifier = Modifier.fillMaxWidth().height(340.dp)",
                                      "modifier = Modifier.fillMaxWidth().wrapContentHeight()")
accounts_screen.write_text(accounts_text, encoding="utf-8")

# Keep the skin/cape editor, but replace its 3D viewport with a vertical, text-only information area.
wardrobe = APP / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/NuxWardrobeDialog.kt"
wardrobe_text = wardrobe.read_text(encoding="utf-8")
marker = ") { info ->"
if marker not in wardrobe_text:
    raise SystemExit("BL-Client wardrobe body anchor missing")
body_pos = wardrobe_text.index(marker) + len(marker)
layout_start = wardrobe_text.index("        if (info.narrow) {", body_pos)
layout_end = wardrobe_text.index("\n    }\n}", layout_start)
wardrobe_layout = """        Column(
            modifier = Modifier.fillMaxSize()
                .verticalScroll(rememberScrollState())
                .padding(start = 16.dp, end = 16.dp, bottom = 14.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            controls()
        }"""
wardrobe_text = wardrobe_text[:layout_start] + wardrobe_layout + wardrobe_text[layout_end:]
wardrobe_text = wardrobe_text.replace(
    "    // Kartu pratinjau 3D (satu-satunya tempat WebView dipasang)",
    "    // Pratinjau model disembunyikan; perubahan kulit dan jubah diterapkan setelah disimpan."
)
# Remove any leftover viewport lambda between its comment and the settings controls.
vstart = wardrobe_text.find("    val viewport: @Composable (Modifier) -> Unit")
vend = wardrobe_text.find("    // Kolom pengaturan:", vstart)
if vstart >= 0 and vend > vstart:
    wardrobe_text = wardrobe_text[:vstart] + wardrobe_text[vend:]
wardrobe.write_text(wardrobe_text, encoding="utf-8")

# Disable the legacy runtime download/launch path. Existing old instances are preserved but cannot be launched.
dashboard = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/DashboardScreen.kt"
dashboard_text = dashboard.read_text(encoding="utf-8")
legacy_start = dashboard_text.find("    // Starling: berkas resmi Minecraft")
legacy_end = dashboard_text.find("    // Tombol Batal di dialog unduhan.", legacy_start)
if legacy_start < 0 or legacy_end < 0:
    raise SystemExit("BL-Client legacy download-flow block not found")
dashboard_text = dashboard_text[:legacy_start] + dashboard_text[legacy_end:]
legacy_branch = """        // Mesin Rust (Starling): tanpa JVM. Berkas resmi game diunduh launcher dulu (dialog Amber); sesudahnya
        // Starling dibuka dan menyiapkan game di HP.
        if (StarlingEngine.isEngine(inst.loader)) {
            if (StarlingFiles.needsDownload(context)) {
                downloadStarlingFiles(inst)
            } else {
                StarlingEngine.launch(context, inst, account)
            }
            return
        }

"""
if legacy_branch not in dashboard_text:
    raise SystemExit("BL-Client legacy launch branch not found")
dashboard_text = dashboard_text.replace(
    legacy_branch,
    """        if (inst.loader.contains("rust", ignoreCase = true) ||
            inst.loader.contains("starling", ignoreCase = true) ||
            inst.loader.contains("horizon", ignoreCase = true)) {
            Toast.makeText(context,
                "Эта сборка больше не поддерживается. Создай новую сборку Minecraft Java.",
                Toast.LENGTH_LONG).show()
            currentTab = "versions"
            return
        }

""", 1
)
old_create_flow = """                                    if (StarlingEngine.isEngine(newInst.loader) && StarlingFiles.needsDownload(context)) {
                                        // Starling: berkas resmi game diunduh launcher, langsung setelah instance dibuat
                                        Toast.makeText(context, "Instance ${newInst.name} dibuat. Mengunduh game...", Toast.LENGTH_SHORT).show()
                                        downloadStarlingFiles(newInst)
                                    } else if (newInst.isDownloaded) {
                                        // Mesin Horizon (Rust) tidak butuh unduhan lewat launcher
                                        Toast.makeText(context, "Instance ${newInst.name} berhasil dibuat!", Toast.LENGTH_SHORT).show()
                                    } else {
                                        // Langsung unduh supaya mod tidak ditambahkan sebelum instance terpasang
                                        Toast.makeText(context, "Instance ${newInst.name} dibuat. Mengunduh game...", Toast.LENGTH_SHORT).show()
                                        installInstance(newInst)
                                    }"""
new_create_flow = """                                    if (newInst.isDownloaded) {
                                        Toast.makeText(context, "Сборка ${newInst.name} создана.", Toast.LENGTH_SHORT).show()
                                    } else {
                                        Toast.makeText(context, "Сборка ${newInst.name} создана. Начинается установка Minecraft.", Toast.LENGTH_SHORT).show()
                                        installInstance(newInst)
                                    }"""
if old_create_flow not in dashboard_text:
    raise SystemExit("BL-Client create-instance engine flow not found")
dashboard_text = dashboard_text.replace(old_create_flow, new_create_flow, 1)
dashboard_text = dashboard_text.replace(
    "onRepair = if (StarlingEngine.isEngine(inst.loader)) null else {",
    "onRepair = {"
)
# The readiness and Rust-progress helpers are replaced by the Java-only check.
ready_start = dashboard_text.find("/**\n * Siap dimainkan?")
ready_end = dashboard_text.find("\n@Composable\nprivate fun DownloadDialogHost", ready_start)
if ready_start < 0 or ready_end < 0:
    raise SystemExit("BL-Client readiness/progress helper block not found")
dashboard_text = dashboard_text[:ready_start] + """private fun isInstanceReadyToPlay(context: Context, inst: Instance): Boolean =
    inst.isDownloaded && InstanceManager.isInstanceDownloaded(context, inst)
""" + dashboard_text[ready_end:]
dashboard_text = dashboard_text.replace(
    'if (StarlingEngine.isEngine(instance.loader)) {\n                            "Tanpa Java"\n                        } else {',
    'if (false) {\n                            "Java"\n                        } else {'
)
dashboard_text = dashboard_text.replace("import com.israadev.nuxlauncher.core.horizon.StarlingEngine\n", "")
dashboard_text = dashboard_text.replace("import com.israadev.nuxlauncher.core.horizon.StarlingFiles\n", "")
dashboard_text = dashboard_text.replace(
    "val liquid = AmberUi.style == AmberStyle.LIQUID && Build.VERSION.SDK_INT >= Build.VERSION_CODES.S",
    "val liquid = false"
)
dashboard_text = dashboard_text.replace(
    "if (launcherSettings.snowEnabled) {\n                HomeEffectBackLayer(",
    "if (false) {\n                HomeEffectBackLayer("
)
dashboard_text = dashboard_text.replace(
    "if (launcherSettings.desktopMode) {",
    "if (false && launcherSettings.desktopMode) {", 1
)
wallpaper_block = """                HomeBackground(
                    customFile = if (hasCustomBg) bgFile else null,
                    version = bgVersion,
                    videoFile = if (hasVideoBg && hasCustomBg) bgVideoFile else null,
                    animate = animateBackground,
                    videoVolume = videoVolume,
                    ambient = null,
                    modifier = Modifier.fillMaxSize()
                )"""
if wallpaper_block not in dashboard_text:
    raise SystemExit("BL-Client global wallpaper layer anchor missing")
dashboard_text = dashboard_text.replace(
    wallpaper_block,
    """                Box(Modifier.fillMaxSize().background(Color(0xFF080A0D)))"""
)
dashboard.write_text(dashboard_text, encoding="utf-8")

# Remove wallpaper pickers from the launcher display settings page.
settings_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt"
settings_text = settings_screen.read_text(encoding="utf-8")
settings_text = re.sub(
    r'^\s*Icons\.Outlined\.Image to "Фон и эффекты",?\s*\n',
    '',
    settings_text,
    flags=re.MULTILINE
)
settings_text = settings_text.replace('SettingsGroup("Latar & efek") {',
                                      'if (false) SettingsGroup("Latar & efek") {')
settings_text = settings_text.replace('SettingsGroup("Fon & efek") {',
                                      'if (false) SettingsGroup("Fon & efek") {')
settings_screen.write_text(settings_text, encoding="utf-8")

# Keep the byte amount in the installation messages, and translate all major phases.
downloader = APP / "src/main/java/com/israadev/nuxlauncher/core/download/MinecraftDownloader.kt"
downloader_text = downloader.read_text(encoding="utf-8")
for old, new in (
    ('onProgress(0.05f, "Mengambil metadata versi ${instance.mcVersion}...")',
     'onProgress(0.05f, "Проверка версии Minecraft ${instance.mcVersion}...")'),
    ('onProgress(0.10f, "Membaca konfigurasi versi...")',
     'onProgress(0.10f, "Подготовка файлов версии...")'),
    ('"Mengunduh client Minecraft (%.1f / %.1f MB - %d%%)..."',
     '"Загрузка Minecraft: %.1f / %.1f МБ (%d%%)"'),
    ('"Mengunduh libraries ($count/$totalLibs)..."',
     '"Загрузка библиотек: $count / $totalLibs файлов"'),
    ('"Mengunduh aset game ($count/$totalObjects)..."',
     '"Ресурсы игры: %d / %d файлов · %.1f / %.1f МБ"'),
    ('"Memverifikasi asset index ${assetIndex.id}..."',
     '"Проверка списка ресурсов игры..."'),
    ('"Menyiapkan Fabric Loader..."', '"Подготовка загрузчика Fabric..."'),
    ('"Mengambil profil Fabric ($loaderVer)..."', '"Проверка конфигурации Fabric ($loaderVer)..."'),
    ('"Mengunduh library Fabric ($count/$totalFabricLibs)..."',
     '"Библиотеки Fabric: $count / $totalFabricLibs файлов"'),
    ('"Instalasi selesai!"', '"Установка завершена"')
):
    downloader_text = downloader_text.replace(old, new)
downloader_text = downloader_text.replace(
    'onProgress(p, "Ресурсы игры: %d / %d файлов · %.1f / %.1f МБ")',
    'onProgress(p, String.format(java.util.Locale.US, "Ресурсы игры: %d / %d файлов · %.1f / %.1f МБ", count, totalObjects, done.toDouble() / (1024.0 * 1024.0), totalBytes.toDouble() / (1024.0 * 1024.0)))'
)
downloader.write_text(downloader_text, encoding="utf-8")

runtime = APP / "src/main/java/com/israadev/nuxlauncher/core/runtime/JavaRuntimeManager.kt"
runtime_text = runtime.read_text(encoding="utf-8")
for old, new in (
    ("Mengekstrak Java Runtime", "Распаковка Java"),
    ("Mengekstrak runtime universal", "Распаковка среды Java"),
    ("Mengekstrak native binary", "Распаковка системных файлов Java"),
    ("Membongkar bytecode Java 8", "Подготовка файлов Java 8"),
    ("Memverifikasi izin sistem OpenJDK", "Проверка Java"),
    ("Ekstraksi OpenJDK", "Подготовка Java")
):
    runtime_text = runtime_text.replace(old, new)
runtime.write_text(runtime_text, encoding="utf-8")

print("BL-Client 0.8.0 full portrait UI and Java-only launcher presentation applied.")


# ---------------------------------------------------------------------------
# BL-Client 0.8.1 — legacy runtime removal and verified installation totals.
# ---------------------------------------------------------------------------

# Main screen: apply the legacy compatibility migration only to legacy home layouts.
home_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/BLHomeScene.kt"
home_text = home_screen.read_text(encoding="utf-8")
if "instances: List<Instance>" not in home_text:
    home_anchor = '    val guideController = LocalBLGuideController.current\n    val accountName = account?.username ?: "Гость"'
    home_replacement = '''    val guideController = LocalBLGuideController.current
    val legacyBuild = instance?.loader?.let {
        it.contains("rust", true) || it.contains("starling", true) || it.contains("horizon", true)
    } ?: false
    val accountName = account?.username ?: "Гость"'''
    if home_anchor not in home_text:
        raise SystemExit("BL-Client home legacy-state anchor missing")
    home_text = home_text.replace(home_anchor, home_replacement, 1)
    home_text = home_text.replace(
        'Text(instance?.name ?: "Сборка не выбрана", color = BLWhite,',
        'Text(if (legacyBuild) "Старая сборка" else instance?.name ?: "Сборка не выбрана", color = BLWhite,',
        1
    )
    home_text = home_text.replace("                    if (instance != null) {", "                    if (instance != null && !legacyBuild) {", 1)
    home_text = home_text.replace("                enabled = instance != null", "                enabled = instance != null && !legacyBuild", 1)
    home_text = home_text.replace(
        'instance == null -> "СНАЧАЛА СОЗДАЙ СБОРКУ"',
        'instance == null || legacyBuild -> "СОЗДАТЬ НОВУЮ СБОРКУ"',
        1
    )
    home_text = home_text.replace(
        'HomeInfoRow("Статус", if (isReady) "Готово к запуску" else "Требуется установка")',
        '''HomeInfoRow("Статус", when {
                        legacyBuild -> "Старая сборка не поддерживается"
                        isReady -> "Готово к запуску"
                        else -> "Требуется установка"
                    })''',
        1
    )
    home_screen.write_text(home_text, encoding="utf-8")
else:
    print("BL-Client 0.9.8 home detected; skipped legacy home migration")

# Versions page: old saved builds are shown with a neutral label and cannot be edited.
versions_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/BLInstalledVersions.kt"
versions_text = versions_screen.read_text(encoding="utf-8")
versions_helpers = '''private fun blIsLegacyInstance(instance: Instance): Boolean =
    instance.loader.contains("rust", true) ||
        instance.loader.contains("starling", true) ||
        instance.loader.contains("horizon", true)

private fun blInstanceTitle(instance: Instance): String =
    if (blIsLegacyInstance(instance)) "Старая сборка" else instance.name

private fun blInstanceSubtitle(instance: Instance): String =
    if (blIsLegacyInstance(instance)) {
        "Minecraft " + instance.mcVersion + "  ·  НЕ ПОДДЕРЖИВАЕТСЯ"
    } else {
        "Minecraft " + instance.mcVersion + "  ·  " + instance.loader.uppercase()
    }

'''
if "private fun blIsLegacyInstance(instance: Instance)" not in versions_text:
    if "@Composable\nfun BLVersionsPage(" not in versions_text:
        raise SystemExit("BL-Client versions screen helper insertion anchor missing")
    versions_text = versions_text.replace(
        "@Composable\nfun BLVersionsPage(",
        versions_helpers + "@Composable\nfun BLVersionsPage(",
        1
    )
versions_text = versions_text.replace(
    "Text(instance.name, color = BLVersionText,",
    "Text(blInstanceTitle(instance), color = BLVersionText,"
)
versions_text = re.sub(
    r'Text\("Minecraft \$\{instance\.mcVersion\}  ·  \$\{if \(instance\.loader\.contains.*?else instance\.loader\.uppercase\(\)\}",\s*color = BLVersionMuted, fontSize = 10\.sp\)',
    'Text(blInstanceSubtitle(instance), color = BLVersionMuted, fontSize = 10.sp)',
    versions_text,
    count=1,
    flags=re.S
)
versions_text = versions_text.replace(
    'if (instance.isDownloaded) "ФАЙЛЫ УСТАНОВЛЕНЫ" else "ТРЕБУЕТСЯ УСТАНОВКА",',
    '''when {
                                    blIsLegacyInstance(instance) -> "СТАРАЯ СБОРКА НЕ ПОДДЕРЖИВАЕТСЯ"
                                    instance.isDownloaded -> "ФАЙЛЫ УСТАНОВЛЕНЫ"
                                    else -> "ТРЕБУЕТСЯ УСТАНОВКА"
                                },''',
    1
)
versions_text = versions_text.replace(
    """                        } else {
                            OutlinedButton(
                                onClick = { onEdit(instance) },""",
    """                        } else if (blIsLegacyInstance(instance)) {
                            Text("НЕ ПОДДЕРЖИВАЕТСЯ", color = BLVersionMuted,
                                fontSize = 9.sp, fontWeight = FontWeight.Bold)
                        } else {
                            OutlinedButton(
                                onClick = { onEdit(instance) },""",
    1
)
versions_text = re.sub(
    r'Text\("Minecraft \$\{instance\.mcVersion\}  /  \$\{instance\.loader\.uppercase\(\)\}",',
    'Text(blInstanceSubtitle(instance),',
    versions_text,
    count=1
)
versions_screen.write_text(versions_text, encoding="utf-8")

# Remove the unsupported runtime from the loader picker.
ci_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/CreateInstanceScreen.kt"
ci_text = ci_screen.read_text(encoding="utf-8")
legacy_loader_row = '    CiLoader(StarlingEngine.LOADER_ID, StarlingEngine.DISPLAY_NAME, Icons.Outlined.ViewInAr),\n'
if legacy_loader_row in ci_text:
    ci_text = ci_text.replace(legacy_loader_row, "", 1)
legacy_notice = """                        if (isEngine) {
                            item(key = "engine-notice") { CiEngineNotice(status = engineStatus) }
                        } else if (hasYearVersions) {"""
if legacy_notice not in ci_text:
    raise SystemExit("BL-Client legacy loader notice anchor missing")
ci_text = ci_text.replace(legacy_notice, """                        if (hasYearVersions) {""", 1)
ci_screen.write_text(ci_text, encoding="utf-8")

# Hide legacy catalogs and sanitize the instance picker in the mods/resources section.
mods_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/ModsScreen.kt"
mods_text = mods_screen.read_text(encoding="utf-8")
mods_text = mods_text.replace(
    "val rustEngine = StarlingEngine.isRust(selectedInstance?.loader)",
    "val rustEngine = false"
)
mods_text = mods_text.replace(
    "val starlingInstance = StarlingEngine.isEngine(selectedInstance?.loader)",
    "val starlingInstance = false"
)
mods_text = re.sub(
    r'options = InstanceManager\.pinnedFirst\(instances\)\.map \{ it\.id to .*?\ },',
    '''options = InstanceManager.pinnedFirst(instances).map { inst ->
                val legacy = inst.loader.contains("rust", true) ||
                    inst.loader.contains("starling", true) || inst.loader.contains("horizon", true)
                val displayName = if (legacy) "Старая сборка" else inst.name
                val loaderLabel = if (legacy) "НЕ ПОДДЕРЖИВАЕТСЯ" else inst.loader.uppercase()
                inst.id to (displayName + " · " + inst.mcVersion + " · " + loaderLabel)
            },''',
    mods_text,
    count=1
)
mods_screen.write_text(mods_text, encoding="utf-8")

# Hide the legacy runtime settings even from Settings search.
settings_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt"
settings_text = settings_screen.read_text(encoding="utf-8")
for old in (
    "searching || (section == 4 && rustTab == 0)",
    "searching || (section == 4 && rustTab == 1)",
    "searching || (section == 4 && rustTab == 2)"
):
    settings_text = settings_text.replace(old, "false")
settings_screen.write_text(settings_text, encoding="utf-8")

# Graphite accents and white text replace unreadable white/yellow-filled controls.
amber_ui = APP / "src/main/java/com/israadev/nuxlauncher/ui/theme/AmberUi.kt"
amber_ui_text = amber_ui.read_text(encoding="utf-8")
amber_ui_text = amber_ui_text.replace(
    "val AccentSoft: Color get() = accentPreset.soft",
    "val AccentSoft: Color get() = Color(0xFF353D47)"
)
amber_ui_text = amber_ui_text.replace(
    "val ModrinthGreen = Color(0xFF2FDC7A)",
    "val ModrinthGreen = Color(0xFFADB6C1)"
)
amber_ui.write_text(amber_ui_text, encoding="utf-8")

nux_tokens = APP / "src/main/java/com/israadev/nuxlauncher/ui/theme/NuxDesignTokens.kt"
nux_text = nux_tokens.read_text(encoding="utf-8")
for old, new in (
    ("val ErrorRed = Color(0xFFE11D48)", "val ErrorRed = Color(0xFF9AA3AF)"),
    ("val Amber = Color(0xFFFF8A00)", "val Amber = Color(0xFFADB6C1)"),
    ("val AmberDark = Color(0xFFFBBF24)", "val AmberDark = Color(0xFFD8DDE4)"),
    ("val SkyBlueDark = Color(0xFF38BDF8)", "val SkyBlueDark = Color(0xFFADB6C1)"),
    ("val PurpleDark = Color(0xFFC084FC)", "val PurpleDark = Color(0xFFB8C0CA)"),
    ("val SuccessGreen = Color(0xFF16A34A)", "val SuccessGreen = Color(0xFFD8DDE4)"),
    ("val SkyBlue = Color(0xFF2AA9F0)", "val SkyBlue = Color(0xFFADB6C1)")
):
    nux_text = nux_text.replace(old, new)
nux_tokens.write_text(nux_text, encoding="utf-8")

nux_components = APP / "src/main/java/com/israadev/nuxlauncher/ui/components/NuxComponents.kt"
nux_components_text = nux_components.read_text(encoding="utf-8")
old_button_text = """    val textColor = when {
        !enabled -> NuxColors.GrayNeutral.copy(alpha = 0.6f)
        filled && (contentColor == Color.Unspecified || contentColor.luminance() > 0.6f) -> NuxColors.Ink
        !filled && backgroundColor.alpha < 0.5f && contentColor != Color.Unspecified &&
            contentColor.luminance() < 0.05f -> NuxColors.DarkGray
        contentColor == Color.Unspecified -> NuxColors.DarkGray
        else -> contentColor
    }"""
new_button_text = """    val darkFill = backgroundColor.alpha >= 0.9f && backgroundColor.luminance() < 0.45f
    val textColor = when {
        !enabled -> NuxColors.GrayNeutral.copy(alpha = 0.6f)
        darkFill && (contentColor == Color.Unspecified || contentColor.luminance() < 0.35f) -> Color.White
        filled && (contentColor == Color.Unspecified || contentColor.luminance() > 0.6f) -> NuxColors.Ink
        !filled && backgroundColor.alpha < 0.5f && contentColor != Color.Unspecified &&
            contentColor.luminance() < 0.05f -> NuxColors.DarkGray
        contentColor == Color.Unspecified -> NuxColors.DarkGray
        else -> contentColor
    }"""
if old_button_text not in nux_components_text:
    raise SystemExit("BL-Client NuxButton contrast block missing")
nux_components_text = nux_components_text.replace(old_button_text, new_button_text, 1)
nux_components.write_text(nux_components_text, encoding="utf-8")

# Library stage: count valid ready files, including cached files, and show ready / total MB.
downloader = APP / "src/main/java/com/israadev/nuxlauncher/core/download/MinecraftDownloader.kt"
download_text = downloader.read_text(encoding="utf-8")
download_text = download_text.replace(
    "val totalLibs = allowedLibs.size",
    """val totalLibs = allowedLibs.size
            val totalLibBytes = allowedLibs.sumOf { it.downloads?.artifact?.size ?: 0L }""",
    1
)
old_lib_progress = """                            val count = downloadedLibs.incrementAndGet()
                            val p = 0.20f + (count.toFloat() / totalLibs) * 0.40f
                            onProgress(p, "Загрузка библиотек: $count / $totalLibs файлов")"""
new_lib_progress = """                            val count = downloadedLibs.incrementAndGet()
                            val readyBytes = allowedLibs.sumOf { item ->
                                val artifact = item.downloads?.artifact
                                val expected = artifact?.size ?: 0L
                                val file = artifact?.path?.let { SafePaths.resolveInside(libDir, it) }
                                if (file != null && file.isFile &&
                                    (expected <= 0L || file.length() == expected)) file.length() else 0L
                            }.coerceAtMost(totalLibBytes)
                            val fraction = if (totalLibBytes > 0L) {
                                (readyBytes.toFloat() / totalLibBytes.toFloat()).coerceIn(0f, 1f)
                            } else count.toFloat() / totalLibs.toFloat()
                            val p = 0.20f + fraction * 0.40f
                            val byteLabel = if (totalLibBytes > 0L) String.format(
                                java.util.Locale.US, " · %.1f / %.1f МБ",
                                readyBytes.toDouble() / (1024.0 * 1024.0),
                                totalLibBytes.toDouble() / (1024.0 * 1024.0)
                            ) else ""
                            onProgress(p, "Библиотеки: $count / $totalLibs файлов" + byteLabel)"""
if old_lib_progress not in download_text:
    raise SystemExit("BL-Client library progress block missing")
download_text = download_text.replace(old_lib_progress, new_lib_progress, 1)

# Resource objects: count bytes only after the object exists and matches the manifest size.
old_asset_count = """                                    val count = downloadedAssets.incrementAndGet()
                                    val done = doneBytes.addAndGet(entry.value.size.coerceAtLeast(0L))"""
new_asset_count = """                                    val count = downloadedAssets.incrementAndGet()
                                    val expectedReadySize = entry.value.size
                                    val assetHash = entry.value.hash
                                    val assetFile = if (assetHash.length == 40 &&
                                        assetHash.all { it in '0'..'9' || it in 'a'..'f' }) {
                                        File(objectsDir, assetHash.substring(0, 2) + "/" + assetHash)
                                    } else null
                                    val readySize = if (assetFile != null && assetFile.isFile &&
                                        (expectedReadySize <= 0L || assetFile.length() == expectedReadySize)) {
                                        assetFile.length()
                                    } else 0L
                                    val done = doneBytes.addAndGet(readySize)"""
if old_asset_count not in download_text:
    raise SystemExit("BL-Client asset byte counter anchor missing")
download_text = download_text.replace(old_asset_count, new_asset_count, 1)

# Fabric stage: count completed library size, not only the number of attempted downloads.
download_text = download_text.replace(
    "val totalFabricLibs = fabricLibs.size",
    """val totalFabricLibs = fabricLibs.size
                val totalFabricBytes = fabricLibs.sumOf { it.size ?: 0L }""",
    1
)
old_fabric_progress = """                                val count = downloadedFabric.incrementAndGet()
                                val p = 0.94f + (count.toFloat() / totalFabricLibs) * 0.05f
                                onProgress(p, "Библиотеки Fabric: $count / $totalFabricLibs файлов")"""
new_fabric_progress = """                                val count = downloadedFabric.incrementAndGet()
                                val readyBytes = fabricLibs.sumOf { item ->
                                    val relativePath = com.israadev.nuxlauncher.core.fabric.FabricService.artifactToPath(item.name)
                                    val expected = item.size ?: 0L
                                    val file = if (relativePath != null) SafePaths.resolveInside(libDir, relativePath) else null
                                    if (file != null && file.isFile &&
                                        (expected <= 0L || file.length() == expected)) file.length() else 0L
                                }.coerceAtMost(totalFabricBytes)
                                val fraction = if (totalFabricBytes > 0L) {
                                    (readyBytes.toFloat() / totalFabricBytes.toFloat()).coerceIn(0f, 1f)
                                } else count.toFloat() / totalFabricLibs.toFloat()
                                val p = 0.94f + fraction * 0.05f
                                val byteLabel = if (totalFabricBytes > 0L) String.format(
                                    java.util.Locale.US, " · %.1f / %.1f МБ",
                                    readyBytes.toDouble() / (1024.0 * 1024.0),
                                    totalFabricBytes.toDouble() / (1024.0 * 1024.0)
                                ) else ""
                                onProgress(p, "Библиотеки Fabric: $count / $totalFabricLibs файлов" + byteLabel)"""
if old_fabric_progress not in download_text:
    raise SystemExit("BL-Client Fabric progress block missing")
download_text = download_text.replace(old_fabric_progress, new_fabric_progress, 1)
downloader.write_text(download_text, encoding="utf-8")

# Show that cached, already verified files are included in ready / total values.
download_dialog = APP / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/NuxDownloadProgressDialog.kt"
download_dialog_text = download_dialog.read_text(encoding="utf-8")
download_dialog_text = download_dialog_text.replace(
    "СКАЧАНО ДЛЯ ТЕКУЩЕГО ЭТАПА",
    "ГОТОВО / ВСЕГО ДЛЯ ТЕКУЩЕГО ЭТАПА"
)
download_dialog.write_text(download_dialog_text, encoding="utf-8")

print("BL-Client 0.8.1 portrait UI cleanup and complete byte progress applied.")


# ---------------------------------------------------------------------------
# BL-Client 0.8.2 — keep the Minecraft game interface original.
# Restore upstream gameplay menu, touch controls and activity after launcher-only patches.
# ---------------------------------------------------------------------------
import subprocess

upstream_git_root = APP.parent
pinned_upstream_commit = "acdf5a18625a72731aa73cb638b23456c0c21fc5"
game_files_to_keep_original = (
    "app/src/main/java/com/israadev/nuxlauncher/GameActivity.kt",
    "app/src/main/java/com/israadev/nuxlauncher/ui/dialogs/GameMenuSheet.kt",
    "app/src/main/java/com/israadev/nuxlauncher/ui/control/ControlSkin.kt",
)
for relative_path in game_files_to_keep_original:
    original = subprocess.run(
        ["git", "-C", str(upstream_git_root), "show",
         pinned_upstream_commit + ":" + relative_path],
        check=True,
        stdout=subprocess.PIPE
    ).stdout
    target = upstream_git_root / relative_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(original)

# BL-Client uses graphite instead of the upstream yellow accent throughout its app UI.
amber_theme = APP / "src/main/java/com/israadev/nuxlauncher/ui/theme/AmberTheme.kt"
amber_theme_text = amber_theme.read_text(encoding="utf-8")
amber_theme_text = amber_theme_text.replace(
    "val Yellow = Color(0xFFF2F3F5)",
    "val Yellow = Color(0xFF353D47)"
)
amber_theme_text = amber_theme_text.replace(
    "val YellowSoft = Color(0xFFFFFFFF)",
    "val YellowSoft = Color(0xFFD9DEE5)"
)
amber_theme_text = amber_theme_text.replace(
    "val YellowTint = Color(0x26FFFFFF)",
    "val YellowTint = Color(0x26353D47)"
)
amber_theme.write_text(amber_theme_text, encoding="utf-8")

print("BL-Client 0.8.2 original Minecraft game UI restored; graphite app palette finalized.")


# ---------------------------------------------------------------------------
# BL-Client 0.8.3 — final startup motion, accessible selected controls and
# no unused raster wallpaper or rotating-profile copy.
# ---------------------------------------------------------------------------

amber_theme = APP / "src/main/java/com/israadev/nuxlauncher/ui/theme/AmberTheme.kt"
amber_theme_text = amber_theme.read_text(encoding="utf-8")
amber_theme_text = amber_theme_text.replace(
    "val Ink = Color(0xFF111111)",
    "val Ink = Color(0xFFF4F6F8)"
)
amber_theme_text = amber_theme_text.replace(
    "val YellowTint = Color(0x26353D47)",
    "val YellowTint = Color(0x26353D47)"
)
amber_theme_text = amber_theme_text.replace(
    "val DangerSoft = Color(0xFFFFA399)",
    "val DangerSoft = Color(0xFFB8BDC5)"
)
amber_theme_text = amber_theme_text.replace(
    "val DangerTint = Color(0x1FFF5A4D)",
    "val DangerTint = Color(0x26353D47)"
)
amber_theme_text = amber_theme_text.replace(
    "val Good = Color(0xFF34D399)",
    "val Good = Color(0xFFADB6C1)"
)
amber_theme.write_text(amber_theme_text, encoding="utf-8")

nux_tokens = APP / "src/main/java/com/israadev/nuxlauncher/ui/theme/NuxDesignTokens.kt"
nux_tokens_text = nux_tokens.read_text(encoding="utf-8")
nux_tokens_text = nux_tokens_text.replace(
    "val Ink = Color(0xFF111111)",
    "val Ink = Color(0xFFF4F6F8)"
)
nux_tokens_text = nux_tokens_text.replace(
    "val ForestDark = Ink",
    "val ForestDark = Color(0xFF242A32)"
)
nux_tokens.write_text(nux_tokens_text, encoding="utf-8")

# Ensure the selected-state text for all the custom chips is white on graphite.
amber_parts = APP / "src/main/java/com/israadev/nuxlauncher/ui/components/AmberParts.kt"
amber_parts_text = amber_parts.read_text(encoding="utf-8")
amber_parts_text = amber_parts_text.replace(
    "color = if (checked) Amber.Ink else Amber.TextDim",
    "color = if (checked) Color.White else Amber.TextDim"
)
amber_parts_text = amber_parts_text.replace(
    "color = if (on) Amber.Ink else Amber.TextDim",
    "color = if (on) Color.White else Amber.TextDim"
)
amber_parts.write_text(amber_parts_text, encoding="utf-8")

# The old 3D first-world gesture explanation is no longer part of the launcher.
launch_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/BLLaunchExperience.kt"
launch_text = launch_screen.read_text(encoding="utf-8")
launch_text = launch_text.replace(
    "В настройках подбери память и рендерер. В редакторе управления перемещай кнопки, меняй их размер и назначай клавиши. В игре боковая панель открывается жестом от левого края.",
    "В настройках подбери объём памяти и графический рендерер. В редакторе управления перемещай кнопки, меняй их размер и назначай клавиши Minecraft."
)
hint_start = launch_text.find("@Composable\\nfun BLFirstWorldHintDialog(")
if hint_start >= 0:
    launch_text = launch_text[:hint_start].rstrip() + "\\n"
launch_screen.write_text(launch_text, encoding="utf-8")



# ---------------------------------------------------------------------------
# BL-Client 0.8.4 — resumable Mojang, library and asset downloads.
# Keep a stable .part file and use HTTP Range after a connection interruption.
# SHA-1 is checked against Mojang/Fabric metadata before a partial file is installed.
# ---------------------------------------------------------------------------
downloader = APP / "src/main/java/com/israadev/nuxlauncher/core/download/MinecraftDownloader.kt"
download_text = downloader.read_text(encoding="utf-8")
method_start = download_text.find("    internal fun downloadFile(")
method_end = download_text.rfind("\n    }\n}")
if method_start < 0 or method_end < method_start:
    raise SystemExit("BL-Client resumable downloader method anchors not found")
method_end += len("\n    }")

resumable_download_method = r'''    internal fun downloadFile(
        url: String,
        targetFile: File,
        expectedSize: Long = 0L,
        onProgress: ((bytesRead: Long, totalBytes: Long) -> Unit)? = null,
        retries: Int = 3,
        expectedSha1: String? = null
    ) {
        val candidateUrls = getMirrorUrls(url).filter { it.startsWith("https://", ignoreCase = true) }
        if (candidateUrls.isEmpty()) {
            throw IOException("Адрес загрузки отклонён: требуется HTTPS")
        }

        val wantedSha1 = expectedSha1?.trim()?.lowercase()
            ?.takeIf { hash -> hash.length == 40 && hash.all { it in '0'..'9' || it in 'a'..'f' } }
        targetFile.parentFile?.mkdirs()
        val partFile = File(targetFile.parentFile, targetFile.name + ".part")
        val sourceFile = File(targetFile.parentFile, targetFile.name + ".part.source")

        fun sha1Of(file: File): String {
            val digest = MessageDigest.getInstance("SHA-1")
            file.inputStream().use { input ->
                val buffer = ByteArray(64 * 1024)
                while (true) {
                    val read = input.read(buffer)
                    if (read < 0) break
                    digest.update(buffer, 0, read)
                }
            }
            return digest.digest().joinToString("") { "%02x".format(it) }
        }

        fun commitPart() {
            if (targetFile.exists() && !targetFile.delete()) {
                throw IOException("Не удалось заменить файл \${targetFile.name}")
            }
            if (!partFile.renameTo(targetFile)) {
                partFile.copyTo(targetFile, overwrite = true)
                if (!partFile.delete()) {
                    // Целевой файл уже проверен; лишний временный файл не должен ломать установку.
                    partFile.deleteOnExit()
                }
            }
            sourceFile.delete()
        }

        var lastError: Exception? = null
        var useHttp1 = false

        for (candidateUrl in candidateUrls) {
            // Без контрольной суммы нельзя безопасно объединять части с разных зеркал.
            // С известным SHA-1 итоговая проверка гарантирует целостность объединённого файла.
            if (partFile.exists() && partFile.length() > 0L && wantedSha1 == null) {
                val previousSource = runCatching { sourceFile.readText(Charsets.UTF_8) }.getOrNull()
                if (previousSource != candidateUrl) {
                    partFile.delete()
                    sourceFile.delete()
                }
            }
            try {
                sourceFile.writeText(candidateUrl, Charsets.UTF_8)
            } catch (e: Exception) {
                throw IOException("Не удалось сохранить состояние загрузки", e)
            }

            for (attempt in 1..retries) {
                try {
                    val offset = if (partFile.isFile) partFile.length() else 0L
                    val requestBuilder = Request.Builder()
                        .url(candidateUrl)
                        .header("User-Agent", "BL-Client/0.8.4 (Android)")
                    if (offset > 0L) requestBuilder.header("Range", "bytes=$offset-")

                    val response = (if (useHttp1) http1Client else client)
                        .newCall(requestBuilder.build()).execute()

                    response.use { res ->
                        if (res.code == 416) {
                            val remoteTotal = res.header("Content-Range")
                                ?.substringAfterLast('/')
                                ?.toLongOrNull()
                            if (remoteTotal != null && offset == remoteTotal && partFile.isFile) {
                                if (expectedSize > 0L && offset != expectedSize) {
                                    throw IOException("Размер частичного файла не совпадает с манифестом")
                                }
                                if (wantedSha1 != null && sha1Of(partFile) != wantedSha1) {
                                    partFile.delete()
                                    sourceFile.delete()
                                    throw HashMismatchException("Контрольная сумма загруженного файла не совпала")
                                }
                                onProgress?.invoke(offset, expectedSize.takeIf { it > 0L } ?: remoteTotal)
                                commitPart()
                                return
                            }
                            throw IOException("Сервер отклонил продолжение загрузки (HTTP 416)")
                        }

                        if (!res.isSuccessful) {
                            throw IOException("Ошибка загрузки: HTTP \${res.code}")
                        }

                        val rangeStart = res.header("Content-Range")
                            ?.substringAfter("bytes ", "")
                            ?.substringBefore('-')
                            ?.toLongOrNull()
                        if (res.code == 206 && rangeStart != offset) {
                            throw IOException("Сервер вернул неверный диапазон байтов")
                        }
                        if (res.code != 200 && res.code != 206) {
                            throw IOException("Неподдерживаемый ответ сервера: HTTP \${res.code}")
                        }

                        // Сервер мог проигнорировать Range. В ответе 200 начинаем этот файл заново,
                        // а не дописываем полный ответ в конец старой части.
                        val append = res.code == 206 && offset > 0L
                        val effectiveOffset = if (append) offset else 0L
                        val body = res.body ?: throw IOException("Сервер вернул пустой файл")
                        val bodyLength = body.contentLength().takeIf { it > 0L } ?: 0L
                        val totalLength = expectedSize.takeIf { it > 0L }
                            ?: bodyLength.takeIf { it > 0L }?.let { it + effectiveOffset }
                            ?: 0L

                        val digest = if (wantedSha1 != null) MessageDigest.getInstance("SHA-1") else null
                        if (append && digest != null) {
                            partFile.inputStream().use { existing ->
                                val hashBuffer = ByteArray(64 * 1024)
                                while (true) {
                                    val read = existing.read(hashBuffer)
                                    if (read < 0) break
                                    digest.update(hashBuffer, 0, read)
                                }
                            }
                        }

                        onProgress?.invoke(effectiveOffset, totalLength)
                        var bytesReceived = 0L
                        var lastReportAt = 0L
                        FileOutputStream(partFile, append).use { output ->
                            body.byteStream().use { input ->
                                val buffer = ByteArray(64 * 1024)
                                while (true) {
                                    val read = input.read(buffer)
                                    if (read < 0) break
                                    output.write(buffer, 0, read)
                                    digest?.update(buffer, 0, read)
                                    bytesReceived += read
                                    val now = System.currentTimeMillis()
                                    if (onProgress != null && now - lastReportAt >= 100L) {
                                        lastReportAt = now
                                        onProgress.invoke(effectiveOffset + bytesReceived, totalLength)
                                    }
                                }
                                output.flush()
                            }
                        }

                        val actualLength = partFile.length()
                        if (totalLength > 0L && actualLength < totalLength) {
                            throw IOException("Загрузка прервалась: $actualLength из $totalLength байт. Продолжение сохранено.")
                        }
                        if (totalLength > 0L && actualLength > totalLength) {
                            partFile.delete()
                            sourceFile.delete()
                            throw IOException("Размер загруженного файла превышает ожидаемый")
                        }
                        if (expectedSize > 0L && actualLength != expectedSize) {
                            if (actualLength > expectedSize) {
                                partFile.delete()
                                sourceFile.delete()
                            }
                            throw IOException("Размер файла не совпадает: $actualLength из $expectedSize байт")
                        }

                        val actualSha1 = digest?.digest()?.joinToString("") { "%02x".format(it) }
                        if (wantedSha1 != null && actualSha1 != wantedSha1) {
                            partFile.delete()
                            sourceFile.delete()
                            throw HashMismatchException("Контрольная сумма файла не совпала: $candidateUrl")
                        }

                        onProgress?.invoke(actualLength, totalLength)
                        commitPart()
                        return
                    }
                } catch (e: Exception) {
                    lastError = e
                    if (e is HashMismatchException) {
                        partFile.delete()
                        sourceFile.delete()
                        break
                    }
                    // .part и адрес источника остаются на диске: следующая попытка отправит Range
                    // и продолжит с фактически записанного байта, даже после остановки процесса.
                    useHttp1 = true
                    if (attempt < retries) {
                        try {
                            Thread.sleep(150L * attempt)
                        } catch (interrupted: InterruptedException) {
                            Thread.currentThread().interrupt()
                            throw IOException("Загрузка прервана", interrupted)
                        }
                    }
                }
            }
        }

        throw lastError ?: IOException("Не удалось загрузить файл")
    }'''
download_text = download_text[:method_start] + resumable_download_method + download_text[method_end:]
downloader.write_text(download_text, encoding="utf-8")

print("BL-Client 0.8.4 resumable download engine applied.")
print("BL-Client 0.8.3 final polish applied.")


# ---------------------------------------------------------------------------
# BL-Client DEV — background updater notifications.
# The same foreground service now labels Minecraft installs and client updates separately.
# ---------------------------------------------------------------------------
download_service = APP / "src/main/java/com/israadev/nuxlauncher/core/download/DownloadKeepAliveService.kt"
replace(
    download_service,
    '        private const val NOTIFICATION_ID = 4109',
    '''        private const val NOTIFICATION_ID = 4109
        private const val EXTRA_NOTIFICATION_TITLE = "bl_download_notification_title"
        private const val EXTRA_NOTIFICATION_TEXT = "bl_download_notification_text"''',
    "BL download notification extras"
)
replace(
    download_service,
    '''        fun start(context: Context) {
            try {
                ContextCompat.startForegroundService(context, Intent(context, DownloadKeepAliveService::class.java))
            } catch (_: Throwable) {''',
    '''        fun start(
            context: Context,
            notificationTitle: String = Tr.t("Mengunduh Minecraft"),
            notificationText: String = Tr.t("Unduhan lanjut di latar belakang. Jangan tutup paksa aplikasi.")
        ) {
            try {
                val intent = Intent(context, DownloadKeepAliveService::class.java).apply {
                    putExtra(EXTRA_NOTIFICATION_TITLE, notificationTitle)
                    putExtra(EXTRA_NOTIFICATION_TEXT, notificationText)
                }
                ContextCompat.startForegroundService(context, intent)
            } catch (_: Throwable) {''',
    "BL configurable download foreground service"
)
replace(
    download_service,
    "        startAsForeground()",
    "        startAsForeground(intent)",
    "BL foreground notification intent"
)
replace(
    download_service,
    "    private fun startAsForeground() {",
    "    private fun startAsForeground(intent: Intent?) {",
    "BL foreground notification parameters"
)
replace(
    download_service,
    '''            val notification: Notification = NotificationCompat.Builder(this, CHANNEL_ID)
                .setSmallIcon(android.R.drawable.stat_sys_download)
                .setContentTitle(Tr.t("Mengunduh Minecraft"))
                .setContentText(Tr.t("Unduhan lanjut di latar belakang. Jangan tutup paksa aplikasi."))''',
    '''            val notificationTitle = intent?.getStringExtra(EXTRA_NOTIFICATION_TITLE)
                ?: Tr.t("Mengunduh Minecraft")
            val notificationText = intent?.getStringExtra(EXTRA_NOTIFICATION_TEXT)
                ?: Tr.t("Unduhan lanjut di latar belakang. Jangan tutup paksa aplikasi.")
            val notification: Notification = NotificationCompat.Builder(this, CHANNEL_ID)
                .setSmallIcon(android.R.drawable.stat_sys_download)
                .setContentTitle(notificationTitle)
                .setContentText(notificationText)''',
    "BL dynamic foreground notification content"
)

update_manager = APP / "src/main/java/com/israadev/nuxlauncher/core/update/UpdateManager.kt"
replace(
    update_manager,
    '''        if (downloadJob?.isActive == true) return
        val token = ApkDownloader.CancelToken()
        downloadToken = token
        downloadJob = scope.launch { runDownload(app, update, token) }''',
    '''        if (downloadJob?.isActive == true) return
        val token = ApkDownloader.CancelToken()
        downloadToken = token
        com.israadev.nuxlauncher.core.download.DownloadKeepAliveService.start(
            app,
            "Обновление BL-Client",
            "Загрузка обновления продолжается в фоне."
        )
        downloadJob = scope.launch {
            try {
                runDownload(app, update, token)
            } finally {
                com.israadev.nuxlauncher.core.download.DownloadKeepAliveService.stop(app)
            }
        }''',
    "BL app updater foreground download"
)

print("BL-Client background updater notification patch applied.")


# ---------------------------------------------------------------------------
# BL-Client 0.8.5: complete mobile settings and control-editor redesign.
# The settings screen is reorganized for phone width; all original handlers,
# persistence, key mapping and control-layout editing remain connected.
# ---------------------------------------------------------------------------
settings_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt"

# Existing BL-Client Android patch already supplies Russian category labels and hides
# the legacy runtime category. Clarify the touch-control tab label without assuming
# upstream Indonesian labels are still present.
if 'Icons.Outlined.TouchApp to "Сенсор"' in settings_screen.read_text(encoding="utf-8"):
    replace(
        settings_screen,
        'Icons.Outlined.TouchApp to "Сенсор"',
        'Icons.Outlined.TouchApp to "Сенсорное управление"',
        "clarify touch settings tab label"
    )

# Replace the desktop-width navigation pill and narrow search box with a full-width
# search field. The global BL-Client navigation rail remains responsible for app navigation.
settings_text = settings_screen.read_text(encoding="utf-8")
nav_start = settings_text.find("        // Baris atas: навигация и поиск настроек.")
if nav_start < 0:
    nav_start = settings_text.find("        // Baris atas: navigasi di kiri, kolom cari di kanan")
if nav_start < 0:
    raise SystemExit("BL settings top search row anchor missing")
nav_end = settings_text.find("        if (chipNav) {", nav_start)
if nav_end < 0:
    raise SystemExit("BL settings category navigation anchor missing")
settings_text = settings_text[:nav_start] + """        // Единая строка поиска на всю ширину телефона.
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(bottom = 9.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            AmberSearchPill(
                value = query,
                onValueChange = { query = it },
                placeholder = "Поиск по настройкам...",
                modifier = Modifier
                    .fillMaxWidth()
                    .height(44.dp)
            )
        }

""" + settings_text[nav_end:]
settings_screen.write_text(settings_text, encoding="utf-8")

replace(
    settings_screen,
    "                        showIcons = !embedded && activeTabs.size <= 3,\n                        scrollable = embedded,",
    "                        showIcons = false,\n                        scrollable = true,",
    "make settings subcategories horizontally scrollable on phones"
)

# Restyle shared settings controls: visible selected states, strong contrast,
# comfortable tap targets and the BL monochrome palette.
setting_parts = APP / "src/main/java/com/israadev/nuxlauncher/ui/components/NuxSettingParts.kt"
parts_text = setting_parts.read_text(encoding="utf-8")

old_chip = """    val shape = RoundedCornerShape(17.dp)
    Box(
        modifier = modifier
            .height(34.dp)
            .clip(shape)
            .background(if (selected) AmberUi.AccentBrush else SolidColor(AmberUi.GhostFill), shape)
            .border(
                1.dp,
                if (selected) AmberUi.AccentEdge else AmberUi.OutlineStrong,
                shape
            )
            .clickable { onClick() }
            .padding(horizontal = 14.dp),
        contentAlignment = Alignment.Center
    ) {
        Text(
            text = text,
            color = AmberUi.Text,
            fontSize = 12.sp,
            fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
            maxLines = 1
        )
    }"""
new_chip = """    val shape = RoundedCornerShape(12.dp)
    Box(
        modifier = modifier
            .height(40.dp)
            .clip(shape)
            .background(if (selected) Color(0xFFE9EDF1) else Color(0xFF171C22), shape)
            .border(
                1.dp,
                if (selected) Color.White else Color(0xFF343C46),
                shape
            )
            .clickable { onClick() }
            .padding(horizontal = 14.dp),
        contentAlignment = Alignment.Center
    ) {
        Text(
            text = text,
            color = if (selected) Color(0xFF101317) else Color(0xFFF0F2F5),
            fontSize = 12.sp,
            fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
            maxLines = 1
        )
    }"""
if old_chip not in parts_text:
    raise SystemExit("BL settings chip component source block missing")
parts_text = parts_text.replace(old_chip, new_chip, 1)

old_tab = """    val shape = RoundedCornerShape(21.dp)
    Row(
        modifier = modifier
            .height(42.dp)
            .clip(shape)
            .background(if (selected) AmberUi.AccentBrush else SolidColor(AmberUi.GhostFill), shape)
            .border(
                1.dp,
                if (selected) AmberUi.AccentEdge else AmberUi.OutlineStrong,
                shape
            )
            .clickable { onClick() }
            .padding(horizontal = 10.dp),
        horizontalArrangement = Arrangement.Center,
        verticalAlignment = Alignment.CenterVertically
    ) {
        if (showIcon) {
            Icon(
                imageVector = icon,
                contentDescription = null,
                tint = if (selected) Color.White else AmberUi.AccentSoft,
                modifier = Modifier.size(18.dp)
            )
            Spacer(modifier = Modifier.width(8.dp))
        }
        Text(
            text = label,
            color = AmberUi.Text,
            fontSize = 13.sp,
            fontWeight = if (selected) FontWeight.Bold else FontWeight.SemiBold,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis
        )
    }"""
new_tab = """    val shape = RoundedCornerShape(12.dp)
    Row(
        modifier = modifier
            .height(44.dp)
            .clip(shape)
            .background(if (selected) Color(0xFFE9EDF1) else Color(0xFF171C22), shape)
            .border(
                1.dp,
                if (selected) Color.White else Color(0xFF343C46),
                shape
            )
            .clickable { onClick() }
            .padding(horizontal = 13.dp),
        horizontalArrangement = Arrangement.Center,
        verticalAlignment = Alignment.CenterVertically
    ) {
        if (showIcon) {
            Icon(
                imageVector = icon,
                contentDescription = null,
                tint = if (selected) Color(0xFF101317) else Color(0xFFB8C0CA),
                modifier = Modifier.size(17.dp)
            )
            Spacer(modifier = Modifier.width(7.dp))
        }
        Text(
            text = label,
            color = if (selected) Color(0xFF101317) else Color(0xFFF0F2F5),
            fontSize = 12.sp,
            fontWeight = if (selected) FontWeight.Bold else FontWeight.SemiBold,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis
        )
    }"""
if old_tab not in parts_text:
    raise SystemExit("BL settings tab component source block missing")
parts_text = parts_text.replace(old_tab, new_tab, 1)

parts_text = parts_text.replace(
    "checkedThumbColor = Color.White,\n                    checkedTrackColor = AmberUi.Accent,\n                    checkedBorderColor = AmberUi.AccentEdge,",
    "checkedThumbColor = Color(0xFF101317),\n                    checkedTrackColor = Color(0xFFE9EDF1),\n                    checkedBorderColor = Color.White,",
    1
)
if "checkedThumbColor = Color(0xFF101317)" not in parts_text:
    raise SystemExit("BL settings switch palette patch failed")

# The keyboard/controller and version pickers use the same selected-state contract.
parts_text = parts_text.replace(
    ".background(if (selected) NuxColors.YellowPale else NuxColors.SurfaceWhite, shape)",
    ".background(if (selected) Color(0xFFE9EDF1) else NuxColors.SurfaceWhite, shape)",
    1
)
parts_text = parts_text.replace(
    "if (selected) NuxColors.Yellow.copy(alpha = 0.55f) else NuxColors.CardBorder,",
    "if (selected) Color.White else NuxColors.CardBorder,",
    1
)
parts_text = parts_text.replace(
    "color = if (selected) NuxColors.Yellow else NuxColors.DarkGray,",
    "color = if (selected) Color(0xFF101317) else NuxColors.DarkGray,"
)
parts_text = parts_text.replace(
    "tint = NuxColors.Yellow,\n                modifier = Modifier.size(18.dp)",
    "tint = Color(0xFF101317),\n                modifier = Modifier.size(18.dp)",
    1
)
setting_parts.write_text(parts_text, encoding="utf-8")

# Rebuild the floating control editor in a neutral dark/white palette. Its editing
# operations (dragging, key assignment, size, opacity, actions, macros and presets)
# are untouched.
toolbar = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/ControlEditorToolbar.kt"
for old, new in (
    ("private val Gold = Color(0xFFFFD60A)", "private val Gold = Color(0xFFE9EDF1)"),
    ("private val Ink = Color(0xFF111111)", "private val Ink = Color(0xFF101317)"),
    ("private val BarDark = Color(0xE6171717)", "private val BarDark = Color(0xE6101317)"),
    ("private val BarLine = Color(0xFF2E2E2E)", "private val BarLine = Color(0xFF343C46)"),
    ("private val ButtonDark = Color(0xFF2E2E2E)", "private val ButtonDark = Color(0xFF20262E)"),
    ("Color(0xFF381C1C), Color(0xFFFF8A80)", "Color(0xFF30363E), Color(0xFFE1E5EA)"),
    ("Color(0xFFB8B3A0)", "Color(0xFFB8C0CA)"),
):
    if old not in toolbar.read_text(encoding="utf-8"):
        raise SystemExit(f"BL control toolbar style anchor missing: {old}")
    replace(toolbar, old, new, f"BL control toolbar {old}")

button_dialog = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/ControlButtonDialog.kt"
for old, new in (
    ("private val Gold = Color(0xFFFFD60A)", "private val Gold = Color(0xFFE9EDF1)"),
    ("private val GoldSoft = Color(0xFFFFE566)", "private val GoldSoft = Color(0xFFD8DDE3)"),
    ("private val Cream = Color(0xFFE9E4CC)", "private val Cream = Color(0xFFF1F3F6)"),
    ("private val Ink = Color(0xFF111111)", "private val Ink = Color(0xFF101317)"),
    ("private val RailDark = Color(0xFF121212)", "private val RailDark = Color(0xFF0B0D10)"),
    ("private val CardDark = Color(0xFF1B1B1B)", "private val CardDark = Color(0xFF171C22)"),
    ("private val FieldDark = Color(0xFF242424)", "private val FieldDark = Color(0xFF20262E)"),
    ("private val LineDark = Color(0xFF313131)", "private val LineDark = Color(0xFF343C46)"),
    ("private val DangerDark = Color(0xFF3E181B)", "private val DangerDark = Color(0xFF30363E)"),
    ("private val DangerText = Color(0xFFFF8A80)", "private val DangerText = Color(0xFFE1E5EA)"),
    ("private val CardShape = RoundedCornerShape(10.dp)", "private val CardShape = RoundedCornerShape(14.dp)"),
    ("private val FieldShape = RoundedCornerShape(8.dp)", "private val FieldShape = RoundedCornerShape(10.dp)"),
):
    if old not in button_dialog.read_text(encoding="utf-8"):
        raise SystemExit(f"BL button dialog style anchor missing: {old}")
    replace(button_dialog, old, new, f"BL button dialog {old}")

gui_editor = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/CustomGuiEditorScreen.kt"
gui_text = gui_editor.read_text(encoding="utf-8")
gui_text = gui_text.replace("Color(0xFFFFD60A)", "Color(0xFFE9EDF1)")
gui_text = gui_text.replace("Color(0xFF0E0E0E)", "Color(0xFF080A0D)")
gui_text = gui_text.replace("Color(0xFF242424)", "Color(0xFF303741)")
gui_editor.write_text(gui_text, encoding="utf-8")

# Orange warning accents in legacy dialogs become neutral BL highlights as well.
tokens = APP / "src/main/java/com/israadev/nuxlauncher/ui/theme/NuxDesignTokens.kt"
tokens_text = tokens.read_text(encoding="utf-8")
if "val Amber = Color(0xFFFF8A00)" in tokens_text:
    tokens_text = tokens_text.replace("val Amber = Color(0xFFFF8A00)", "val Amber = Color(0xFFD8DDE3)", 1)
elif "val Amber = Color(0xFFD5D8DE)" in tokens_text:
    tokens_text = tokens_text.replace("val Amber = Color(0xFFD5D8DE)", "val Amber = Color(0xFFD8DDE3)", 1)
tokens.write_text(tokens_text, encoding="utf-8")

print("BL-Client 0.8.5 settings and control editor redesign applied.")


# ---------------------------------------------------------------------------
# BL-Client 0.8.6: complete Java graphics settings redesign.
# Resolution controls are grouped with graphics; all existing setting callbacks
# and persisted LauncherSettings fields are retained.
# ---------------------------------------------------------------------------
settings_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt"
settings_text = settings_screen.read_text(encoding="utf-8")

performance_marker = 'SettingsPage("Game › Performa"'
graphics_marker = 'SettingsPage("Game › Grafis"'
resolution_marker = '                            SettingsGroup("Resolusi dan FPS") {'
graphics_next_marker = '\n                        }\n\n                        SettingsPage("Game › Grafis"'

performance_start = settings_text.find(performance_marker)
graphics_start = settings_text.find(graphics_marker)
resolution_start = settings_text.find(resolution_marker, performance_start)
resolution_end = settings_text.find(graphics_next_marker, resolution_start)
if min(performance_start, graphics_start, resolution_start, resolution_end) < 0:
    raise SystemExit("BL Graphics redesign: Java performance/graphics page anchors missing")

resolution_group = settings_text[resolution_start:resolution_end]
settings_text = settings_text[:resolution_start] + settings_text[resolution_end:]
graphics_start = settings_text.find(graphics_marker)
graphics_open = settings_text.find("{", graphics_start)
graphics_insert = settings_text.find("\n", graphics_open) + 1
if graphics_start < 0 or graphics_open < 0 or graphics_insert <= 0:
    raise SystemExit("BL Graphics redesign: graphics page insertion point missing")
settings_text = settings_text[:graphics_insert] + resolution_group + "\n\n" + settings_text[graphics_insert:]

settings_text = settings_text.replace(
    'SettingsPage("Game › Performa"',
    'SettingsPage("Игра › Производительность"', 1
)
settings_text = settings_text.replace(
    'SettingsPage("Game › Grafis"',
    'SettingsPage("Игра › Графика"', 1
)

graphics_start = settings_text.find('SettingsPage("Игра › Графика"')
graphics_end = settings_text.find('SettingsPage("Game › Rekam & Streamer"', graphics_start)
if graphics_start < 0 or graphics_end < 0:
    raise SystemExit("BL Graphics redesign: translated graphics page bounds missing")
graphics_block = settings_text[graphics_start:graphics_end]

graphics_replacements = (
    ('SettingsGroup("Resolusi dan FPS")', 'BLGraphicsGroup("Разрешение и экран")'),
    ('SettingsGroup("Renderer")', 'BLGraphicsGroup("Графический движок")'),
    ('SettingsGroup("Vulkan dan Zink")', 'BLGraphicsGroup("Драйверы и графический API")'),
    ('title = "Aturan resolusi"', 'title = "Режим разрешения"'),
    ('desc = "Skala layar mengikuti ukuran layar HP. Kustom memakai ukuran piksel tetap yang kamu ketik."',
     'desc = "Автоматический режим подстраивается под экран телефона. Вручную можно задать точную ширину и высоту."'),
    ('options = listOf(false to "Skala layar", true to "Kustom"),',
     'options = listOf(false to "Автоматически", true to "Вручную"),'),
    ('title = "Ukuran resolusi"', 'title = "Размер изображения"'),
    ('"Mode Hemat sedang menyala, jadi ukuran dikecilkan agar tidak melewati batas Mode Hemat."',
     '"Включён режим энергосбережения: размер изображения ограничен, чтобы не превышать доступный предел."'),
    ('"Ukuran gambar game dalam piksel. Rasio yang beda dari layar membuat gambar melar. " +',
     '"Размер изображения Minecraft в пикселях. Соотношение сторон, отличающееся от экрана, может растянуть картинку. " +'),
    ('"Sisi terpanjang selalu dipakai sebagai lebar."',
     '"Длинная сторона всегда считается шириной."'),
    ('title = "Skala resolusi layar"', 'title = "Масштаб рендеринга"'),
    ('desc = "Lebih kecil = FPS lebih tinggi, gambar lebih buram."',
     'desc = "Меньше масштаб — выше производительность, но изображение становится менее чётким."'),
    ('title = "Kunci layar 60 Hz"', 'title = "Ограничить частоту экрана до 60 Гц"'),
    ('desc = "Layar 90/120 Hz dikunci 60 Hz saat main supaya gerak lebih rata dan sedikit lebih hemat panas. Cocok bila game jarang mencapai 90 FPS. HUD FPS menampilkan Hz yang aktif."',
     'desc = "На экранах 90/120 Гц включает режим 60 Гц во время игры. Может снизить нагрев, если Minecraft не достигает высокой частоты кадров."'),
    ('title = "Optimasi otomatis options.txt"', 'title = "Автооптимизация графики"'),
    ('desc = "Mematikan awan dan bayangan secara otomatis supaya FPS lebih tinggi."',
     'desc = "Автоматически отключает облака и тени в настройках Minecraft, чтобы повысить FPS."'),
    ('title = "Tampilkan FPS dan RAM"', 'title = "Показывать FPS и ОЗУ"'),
    ('desc = "Angka FPS dan pemakaian RAM di sudut layar game. Ketuk angkanya di dalam game untuk membuka menu dan mematikannya."',
     'desc = "Показывает частоту кадров и использование оперативной памяти поверх игры. Нажми на индикатор в игре, чтобы открыть его меню."'),
    ('title = "Abaikan notch"', 'title = "Игнорировать вырез экрана"'),
    ('desc = "Layar game diperluas sampai ke bawah notch (poni kamera) supaya lebih penuh dan imersif. Matikan kalau sebagian layar game tertutup notch. Perubahan dari sini berlaku saat game dimulai; di menu dalam game perubahannya langsung."',
     'desc = "Расширяет игровую область в зону выреза камеры. Отключи параметр, если часть интерфейса Minecraft перекрывается. Изменение применяется при следующем запуске игры."'),
    ('title = "Renderer"', 'title = "Графический движок"'),
    ('desc = activeRendererInfo.summary,',
     'desc = "Выбирает способ вывода изображения Minecraft. При графических ошибках можно попробовать другой совместимый движок.",'),
    ('title = "Konfigurasi renderer"', 'title = "Настройки графического движка"'),
    ('desc = "Pengaturan khusus untuk renderer yang sedang dipakai."',
     'desc = "Дополнительные параметры выбранного графического движка."'),
    ('actionLabel = "Atur"', 'actionLabel = "Настроить"'),
    ('title = "Permukaan game TextureView"', 'title = "Поверхность игрового изображения (TextureView)"'),
    ('desc = "Nyalakan bila tampilan game terputar 90 derajat atau terlihat miring padahal launcher landscape (kasus yang dilaporkan di Minecraft 26.x dengan renderer Zink). Sedikit lebih berat dari bawaan. Berlaku saat game dibuka lagi."',
     'desc = "Включи, если изображение Minecraft повёрнуто на 90° или отображается неправильно в альбомной ориентации. Может немного увеличить нагрузку и применяется после перезапуска игры."'),
    ('title = "Driver Vulkan"', 'title = "Драйвер Vulkan"'),
    ('desc = "Pilih implementasi driver Vulkan yang dipakai sistem/game."',
     'desc = "Выбери вариант драйвера Vulkan, который будет использоваться системой и Minecraft."'),
    ('options = listOf("auto" to "Auto", "system" to "Sistem", "turnip" to "Turnip"),',
     'options = listOf("auto" to "Авто", "system" to "Системный", "turnip" to "Turnip"),'),
    ('title = "API grafis"', 'title = "Графический API"'),
    ('desc = "Atur API grafis yang dipakai Minecraft modern 26.2+."',
     'desc = "Выбери графический интерфейс, используемый современными версиями Minecraft."'),
    ('options = listOf("DEFAULT" to "Default", "OPENGL" to "OpenGL", "VULKAN" to "Vulkan"),',
     'options = listOf("DEFAULT" to "Авто", "OPENGL" to "OpenGL", "VULKAN" to "Vulkan"),'),
    ('title = "Gunakan driver Vulkan sistem"', 'title = "Использовать системный драйвер Vulkan"'),
    ('desc = "Paksa pakai driver Vulkan bawaan HP (bukan Turnip). Memengaruhi renderer Zink."',
     'desc = "Принудительно использует встроенный драйвер телефона вместо Turnip. Влияет на графический движок Zink."'),
    ('title = "V-Sync Zink"', 'title = "Вертикальная синхронизация Zink"'),
    ('desc = "Sinkronisasi vertikal untuk renderer Kopper Zink lewat antarmuka sistem."',
     'desc = "Синхронизирует вывод кадров с частотой экрана при использовании Zink/Kopper."'),
)
for old, new in graphics_replacements:
    if old not in graphics_block:
        raise SystemExit(f"BL Graphics redesign text/style anchor missing: {old[:100]}")
    graphics_block = graphics_block.replace(old, new, 1)
settings_text = settings_text[:graphics_start] + graphics_block + settings_text[graphics_end:]

# The renderer selector and the Adreno safety dialog are part of the graphics flow too.
for old, new in (
    ('text = "PILIH RENDERER GRAFIK",', 'text = "ВЫБОР ГРАФИЧЕСКОГО ДВИЖКА",'),
    ('text = "Sesuaikan backend grafis dengan Minecraft & GPU perangkat",',
     'text = "Подбери движок под версию Minecraft и графический процессор телефона",'),
    ('contentDescription = "Tutup"', 'contentDescription = "Закрыть"'),
    ('"Renderer diubah ke: ${rendererItem.displayName}"', '"Графический движок изменён: ${rendererItem.displayName}"'),
    ('text = "Kesesuaian: ${rendererItem.compatibility}"', 'text = "Совместимость: ${rendererItem.compatibility}"'),
    ('Text("TUTUP", fontWeight = FontWeight.Bold, fontSize = 10.sp)',
     'Text("ЗАКРЫТЬ", fontWeight = FontWeight.Bold, fontSize = 12.sp)'),
    ('text = "PERINGATAN DRIVER ADRENO"', 'text = "ПРЕДУПРЕЖДЕНИЕ О ДРАЙВЕРЕ ADRENO"'),
    ('text = "Launcher mendeteksi perangkatmu menggunakan GPU Adreno. Mengaktifkan opsi ini dapat menyebabkan perender Zink tidak berfungsi atau crash. Apakah Anda yakin ingin mengaktifkannya?"',
     'text = "На устройстве обнаружен графический процессор Adreno. Включение этого параметра может привести к сбоям или запуску Zink. Продолжить?"'),
    ('"BATAL",', '"ОТМЕНА",'),
    ('"AKTIFKAN",', '"ВКЛЮЧИТЬ",'),
):
    if old not in settings_text:
        raise SystemExit(f"BL Graphics dialog translation anchor missing: {old[:100]}")
    settings_text = settings_text.replace(old, new)

# Replace the original compact/green renderer picker with BL's monochrome rounded cards.
for old, new in (
    ('RoundedCornerShape(6.dp)', 'RoundedCornerShape(14.dp)'),
    ('if (isSelected) NuxColors.YellowPale else NuxColors.SurfaceInput',
     'if (isSelected) Color(0xFF262D36) else Color(0xFF151A20)'),
    ('if (isSelected) NuxColors.MintGreen else NuxColors.CardBorder',
     'if (isSelected) Color.White else Color(0xFF343C46)'),
    ('selectedColor = NuxColors.ForestGreen,', 'selectedColor = Color.White,'),
    ('unselectedColor = NuxColors.GrayNeutral', 'unselectedColor = Color(0xFF8F98A4)'),
    ('color = if (isSelected) NuxColors.SageGreen else NuxColors.DarkGray',
     'color = if (isSelected) Color.White else Color(0xFFE1E5EA)'),
    ('tint = NuxColors.SageGreen,', 'tint = Color.White,'),
    ('if (isSelected) NuxColors.ForestGreen else NuxColors.SurfaceElevated',
     'if (isSelected) Color(0xFF353D47) else Color(0xFF20262E)'),
    ('.border(1.dp, NuxColors.CardBorder, RoundedCornerShape(4.dp))',
     '.border(1.dp, Color(0xFF3B444F), RoundedCornerShape(8.dp))'),
    ('RoundedCornerShape(4.dp)', 'RoundedCornerShape(8.dp)'),
    ('color = NuxColors.SageGreen,', 'color = Color(0xFFE9EDF1),'),
):
    settings_text = settings_text.replace(old, new)
settings_screen.write_text(settings_text, encoding="utf-8")

# A dedicated BL graphics group gives this tab its own card hierarchy without changing
# the layout or behavior of the other settings categories or search results.
settings_text = settings_screen.read_text(encoding="utf-8")
if "private fun BLGraphicsGroup(" not in settings_text:
    settings_text += """

@Composable
private fun BLGraphicsGroup(label: String, content: @Composable ColumnScope.() -> Unit) {
    if (LocalSettingsFilter.current != null) {
        Column(content = content)
    } else {
        val shape = RoundedCornerShape(18.dp)
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(bottom = 16.dp)
        ) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(start = 2.dp, bottom = 8.dp, top = 2.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Box(
                    modifier = Modifier
                        .width(4.dp)
                        .height(16.dp)
                        .clip(RoundedCornerShape(4.dp))
                        .background(Color(0xFFE9EDF1))
                )
                Spacer(modifier = Modifier.width(9.dp))
                androidx.compose.material3.Text(
                    text = label,
                    color = Color(0xFFE9EDF1),
                    fontSize = 13.sp,
                    fontWeight = FontWeight.Bold,
                    letterSpacing = 0.25.sp,
                    fontFamily = androidx.compose.ui.text.font.FontFamily.SansSerif,
                    maxLines = 1
                )
            }
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(shape)
                    .background(Color(0xFF12171E), shape)
                    .border(1.dp, Color(0xFF303944), shape)
                    .padding(horizontal = 14.dp, vertical = 4.dp),
                content = content
            )
        }
    }
}
"""
    settings_screen.write_text(settings_text, encoding="utf-8")

# Give settings copy and controls a sharper BL type system. Numeric controls retain their
# original editable behavior; only typography, contrast and the slider palette change.
setting_parts = APP / "src/main/java/com/israadev/nuxlauncher/ui/components/NuxSettingParts.kt"
parts_text = setting_parts.read_text(encoding="utf-8")

for old, new in (
    ('Text(text = "Lebar",', 'Text(text = "Ширина",'),
    ('title = "Lebar",', 'title = "Ширина",'),
    ('Text(text = "Tinggi",', 'Text(text = "Высота",'),
    ('title = "Tinggi",', 'title = "Высота",'),
):
    if old not in parts_text:
        raise SystemExit(f"BL Graphics dimension label anchor missing: {old}")
    parts_text = parts_text.replace(old, new, 1)

old_title = """            color = AmberUi.Text,
            fontSize = 15.sp,
            fontWeight = FontWeight.SemiBold
"""
new_title = """            color = Color(0xFFF2F4F7),
            fontSize = 14.sp,
            fontWeight = FontWeight.Bold,
            fontFamily = androidx.compose.ui.text.font.FontFamily.SansSerif,
            letterSpacing = 0.1.sp
"""
if old_title not in parts_text:
    raise SystemExit("BL Graphics typography title anchor missing")
parts_text = parts_text.replace(old_title, new_title, 1)

old_desc = """                color = AmberUi.TextDim,
                fontSize = 12.sp,
                lineHeight = 16.sp,
"""
new_desc = """                color = Color(0xFFABB4BF),
                fontSize = 12.sp,
                lineHeight = 17.sp,
                fontFamily = androidx.compose.ui.text.font.FontFamily.SansSerif,
"""
if old_desc not in parts_text:
    raise SystemExit("BL Graphics typography description anchor missing")
parts_text = parts_text.replace(old_desc, new_desc, 1)

parts_text = parts_text.replace(
    'fontSize = 12.sp,\n            fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,',
    'fontSize = 13.sp,\n            fontFamily = androidx.compose.ui.text.font.FontFamily.SansSerif,\n            letterSpacing = 0.1.sp,\n            fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,',
    1
)
parts_text = parts_text.replace(
    'fontSize = 12.sp,\n            fontWeight = if (selected) FontWeight.Bold else FontWeight.SemiBold,',
    'fontSize = 13.sp,\n            fontFamily = androidx.compose.ui.text.font.FontFamily.SansSerif,\n            letterSpacing = 0.1.sp,\n            fontWeight = if (selected) FontWeight.Bold else FontWeight.SemiBold,',
    1
)
parts_text = parts_text.replace(
    'activeTrackColor = AmberUi.AccentSoft,\n                    inactiveTrackColor = AmberUi.BorderStrong,',
    'activeTrackColor = Color(0xFFE9EDF1),\n                    inactiveTrackColor = Color(0xFF3A424D),',
    1
)
parts_text = parts_text.replace(
    'text = value,\n                color = AmberUi.Text,\n                fontSize = 15.sp,\n                fontWeight = FontWeight.SemiBold,',
    'text = value,\n                color = Color(0xFFF2F4F7),\n                fontSize = 14.sp,\n                fontWeight = FontWeight.Bold,\n                fontFamily = androidx.compose.ui.text.font.FontFamily.SansSerif,',
    1
)
setting_parts.write_text(parts_text, encoding="utf-8")

print("BL-Client 0.8.6 Java graphics settings redesign applied.")


# ---------------------------------------------------------------------------
# BL-Client 0.8.7: dedicated vertical sound settings section.
# The Java game's individual audio sliders remain inside Minecraft; the
# launcher exposes only the background-video audio settings it actually owns.
# ---------------------------------------------------------------------------
settings_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt"
settings_text = settings_screen.read_text(encoding="utf-8")

sound_category_anchor = '        Triple(1, "Управление", Icons.Outlined.SportsEsports),\n'
if settings_text.count(sound_category_anchor) != 1:
    raise SystemExit("BL Sound redesign: vertical category insertion anchor missing")
settings_text = settings_text.replace(
    sound_category_anchor,
    sound_category_anchor + '        Triple(5, "Звук", Icons.Outlined.VolumeUp),\n',
    1
)

old_background_audio = """                            SettingDivider()
                            SettingSwitchRow(
                                title = "Suara video",
                                desc = "Bawaan mati. Otomatis bisu bila aplikasi lain sedang memutar musik.",
                                checked = bgSound,
                                onCheckedChange = {
                                    bgSound = it
                                    commitSettings()
                                }
                            )
                            if (bgSound) {
                                SettingDivider()
                                SettingSliderRow(
                                    title = "Volume video",
                                    valueText = "$bgVolume%",
                                    value = bgVolume.toFloat(),
                                    valueRange = 0f..100f,
                                    steps = 19,
                                    onValueChange = {
                                        bgVolume = it.roundToInt().coerceIn(0, 100)
                                        commitSettings()
                                    }
                                )
                            }
"""
if settings_text.count(old_background_audio) != 1:
    raise SystemExit("BL Sound redesign: existing background-video audio controls not found exactly once")
settings_text = settings_text.replace(old_background_audio, "", 1)

about_page_anchor = '                        SettingsPage("Tentang", searching || section == 3) {'
if settings_text.count(about_page_anchor) != 1:
    raise SystemExit("BL Sound redesign: About page insertion anchor missing")

sound_page = """                        SettingsPage("Звук", searching || section == 5) {
                            BLSettingsGroup("Звук Minecraft") {
                                SettingFrame(
                                    title = "Громкость игрового мира",
                                    desc = "Музыка, блоки, окружение, существа и игроки регулируются в самой игре."
                                ) {
                                    SettingRowText(
                                        title = "Где изменить громкость",
                                        desc = "Открой Minecraft → Настройки → Музыка и звуки."
                                    )
                                }
                            }

                            BLSettingsGroup("Звук лаунчера") {
                                SettingSwitchRow(
                                    title = "Звук фонового видео",
                                    desc = "Воспроизводить аудио выбранного видео на главном экране. Если другое приложение включает музыку, звук видео автоматически отключается.",
                                    checked = bgSound,
                                    onCheckedChange = {
                                        bgSound = it
                                        commitSettings()
                                    }
                                )
                                if (bgSound) {
                                    SettingDivider()
                                    SettingSliderRow(
                                        title = "Громкость фонового видео",
                                        desc = "Уровень звука видео на главном экране.",
                                        valueText = "$bgVolume%",
                                        value = bgVolume.toFloat(),
                                        valueRange = 0f..100f,
                                        steps = 19,
                                        onValueChange = {
                                            bgVolume = it.roundToInt().coerceIn(0, 100)
                                            commitSettings()
                                        }
                                    )
                                }
                            }
                        }

"""
settings_text = settings_text.replace(about_page_anchor, sound_page + about_page_anchor, 1)

# The rounded monochrome group container is shared by graphics and sound settings.
settings_text = settings_text.replace("BLGraphicsGroup(", "BLSettingsGroup(")
settings_screen.write_text(settings_text, encoding="utf-8")

print("BL-Client 0.8.7 dedicated sound settings section applied.")



# ---------------------------------------------------------------------------
# BL-Client 0.8.8: vertical controls category, separate mod-key page, branded
# in-game overlay, redesigned touch controls and horizontal key-assignment UI.
# All original key events, saved button layouts, macros and gyro callbacks stay
# connected; only the presentation and navigation are changed.
# ---------------------------------------------------------------------------

# Main settings categories remain a vertical rail on every screen size.
settings_screen = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt"
settings_text = settings_screen.read_text(encoding="utf-8")
settings_text = settings_text.replace("val chipNav = embedded && compactNav", "val chipNav = false", 1)

# Add a distinct page for keys used by already-installed mods and commands.
control_tab_anchor = '            Icons.Outlined.Gamepad to "Геймпад"\n'
if settings_text.count(control_tab_anchor) != 1:
    raise SystemExit("BL Controls redesign: translated gamepad tab anchor missing")
if 'Icons.Outlined.Bolt to "Читы"' not in settings_text:
    settings_text = settings_text.replace(
        control_tab_anchor,
        control_tab_anchor.rstrip("\n") + ',\n            Icons.Outlined.Bolt to "Читы"\n',
        1
    )

# Match the restyled monochrome setting cards inside the existing controls pages.
control_start = settings_text.find('SettingsPage("Kontrol › Sentuh"')
display_start = settings_text.find('// ===================== TAMPILAN =====================', control_start)
if control_start < 0 or display_start < 0:
    raise SystemExit("BL Controls redesign: controls page range missing")
control_segment = settings_text[control_start:display_start]
control_segment = control_segment.replace("SettingsGroup(", "BLSettingsGroup(")
settings_text = settings_text[:control_start] + control_segment + settings_text[display_start:]

display_start = settings_text.find('// ===================== TAMPILAN =====================')
cheat_page_anchor = '                        SettingsPage("Tampilan › Umum", searching || (section == 2 && displayTab == 0)) {'
if settings_text.count(cheat_page_anchor) != 1:
    raise SystemExit("BL Controls redesign: display page insertion anchor missing")
cheat_page = """                        SettingsPage("Управление › Читы", searching || (section == 1 && controlTab == 3)) {
                            BLSettingsGroup("Отдельные клавиши для модификаций") {
                                SettingRowText(
                                    title = "Свои кнопки для модов и команд",
                                    desc = "Создавай отдельные экранные кнопки, назначай им клавиши клавиатуры или мыши и добавляй команды. Основные кнопки управления останутся отдельно."
                                )
                                SettingDivider()
                                SettingActionRow(
                                    title = "Настроить кнопки читов и команд",
                                    desc = "Открой редактор, добавь отдельную кнопку и назначь ей клавишу или команду.",
                                    actionLabel = "Открыть редактор",
                                    onClick = onOpenGuiEditor
                                )
                            }

                            BLSettingsGroup("Совместимость") {
                                SettingRowText(
                                    title = "Сторонние модификации",
                                    desc = "BL-Client не устанавливает и не включает читы. Здесь настраиваются только клавиши и экранные кнопки для тех модификаций, которые уже установлены отдельно."
                                )
                            }
                        }

"""
settings_text = settings_text.replace(cheat_page_anchor, cheat_page + cheat_page_anchor, 1)
settings_screen.write_text(settings_text, encoding="utf-8")

# Use a modern graphite keycap design for all on-screen buttons and the joystick.
control_skin = APP / "src/main/java/com/israadev/nuxlauncher/ui/control/ControlSkin.kt"
control_text = control_skin.read_text(encoding="utf-8")
control_text = control_text.replace("val Ink = Color(0xFF08090B)", "val Ink = Color(0xFF101317)")
control_text = control_text.replace("val Yellow = Color(0xFFF4F5F7)", "val Yellow = Color(0xFFE9EDF1)")
control_text = control_text.replace("val YellowSoft = Color(0xFFB8BDC5)", "val YellowSoft = Color(0xFFB8C0CA)")
control_text = control_text.replace(
    'spec.system -> if (pressed) ControlSkin.Yellow else Color.White.copy(alpha = 0.58f + 0.32f * k)',
    'spec.system -> if (pressed) ControlSkin.Ink else Color.White.copy(alpha = 0.82f + 0.16f * k)'
)
base_start = control_text.find("private fun DrawScope.drawButtonBase(")
base_end = control_text.find("\n/** Persegi dengan hanya sudut", base_start)
if base_start < 0 or base_end < 0:
    raise SystemExit("BL Controls redesign: touch-button renderer anchor missing")
new_button_base = """private fun DrawScope.drawButtonBase(spec: SkinSpec, pressed: Boolean, selected: Boolean) {
    val w = size.width
    val h = size.height
    val k = spec.opacity
    val radius = min(spec.cornerDp.dp.toPx(), min(w, h) / 2f)
    val f = if (spec.system) 1f else spec.fade

    // Controls use a matte graphite keycap, a precise cool-grey edge and a
    // high-contrast light state while pressed. No legacy yellow/glass skin.
    if (f <= 0f && !selected) {
        if (spec.guide) drawGuideOutline(radius, 0.55f)
        return
    }

    val fillColor = when {
        pressed -> Color(0xFFE9EDF1)
        selected -> Color(0xFF3A4552)
        spec.system -> Color(0xE60B1016)
        spec.primary -> Color(0xE6222B36)
        else -> Color(0xD9171D25)
    }
    val edgeColor = when {
        pressed -> Color.White
        selected -> Color(0xFFF4F6F8)
        spec.system -> Color(0xFF687483)
        else -> Color(0xFF7D8998).copy(alpha = 0.48f + 0.16f * k)
    }
    val fill = fillColor.copy(alpha = fillColor.alpha * f)
    val edge = edgeColor.copy(alpha = edgeColor.alpha * f)
    val sw = (if (selected) 2.0f else if (spec.primary) 1.5f else 1.2f).dp.toPx()

    if (spec.cornerMask == ControlCorners.ALL) {
        drawRoundRect(color = fill, cornerRadius = CornerRadius(radius))
        drawRoundRect(
            color = edge,
            topLeft = Offset(sw / 2f, sw / 2f),
            size = Size(w - sw, h - sw),
            cornerRadius = CornerRadius(max(radius - sw / 2f, 0f)),
            style = Stroke(width = sw)
        )
    } else {
        drawMaskedRect(fill, radius, spec.cornerMask, 0f, Fill)
        drawMaskedRect(edge, radius, spec.cornerMask, sw / 2f, Stroke(width = sw))
    }
    if (spec.guide && !selected && f < 1f) drawGuideOutline(radius, 0.55f * (1f - f))
}
"""
control_text = control_text[:base_start] + new_button_base + control_text[base_end:]

# The left half of the floating menu is now the BL identity mark, drawn by Compose.
# Leave that half empty in the canvas and retain the eye action on the right.
control_text = control_text.replace(
    'drawControlIcon("gear", w * 0.25f, h / 2f, s, if (pressedSide == 1) ControlSkin.Yellow else rest)\n',
    ''
)
control_text = control_text.replace("val knobHot = if (tinted) ControlLook.lighten(tint, 0.20f) else 0xFFFFD60A.toInt()",
                                    "val knobHot = if (tinted) ControlLook.lighten(tint, 0.20f) else 0xFFE9EDF1.toInt()")
control_skin.write_text(control_text, encoding="utf-8")

# Put the user's own launcher icon in the floating in-game menu button.
control_overlay = APP / "src/main/java/com/israadev/nuxlauncher/ui/control/ControlOverlay.kt"
overlay_text = control_overlay.read_text(encoding="utf-8")
for anchor, addition in (
    ("import androidx.compose.foundation.gestures.awaitEachGesture\n",
     "import androidx.compose.foundation.Image\nimport androidx.compose.foundation.gestures.awaitEachGesture\n"),
    ("import androidx.compose.foundation.layout.offset\n",
     "import androidx.compose.foundation.layout.offset\nimport androidx.compose.foundation.layout.padding\n"),
    ("import androidx.compose.runtime.Composable\n",
     "import androidx.compose.foundation.shape.RoundedCornerShape\nimport androidx.compose.runtime.Composable\n"),
    ("import androidx.compose.ui.draw.drawBehind\n",
     "import androidx.compose.ui.draw.clip\nimport androidx.compose.ui.draw.drawBehind\n"),
    ("import androidx.compose.ui.graphics.Color\n",
     "import androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.layout.ContentScale\nimport androidx.compose.ui.res.painterResource\n"),
    ("import com.israadev.nuxlauncher.FpsMode\n",
     "import com.israadev.nuxlauncher.FpsMode\nimport com.israadev.nuxlauncher.R\n")
):
    if addition not in overlay_text:
        if anchor not in overlay_text:
            raise SystemExit("BL Controls redesign: overlay import anchor missing: " + anchor.strip())
        overlay_text = overlay_text.replace(anchor, addition, 1)

pill_anchor = """            .pointerInput(Unit) {
                detectTapGestures(
                    onPress = { at ->
                        pressedSide = if (at.x < size.width / 2f) 1 else 2
                        tryAwaitRelease()
                        pressedSide = 0
                    },
                    onTap = { at -> if (at.x < size.width / 2f) openMenu() else toggleUi() }
                )
            }
    )
}"""
pill_replacement = """            .pointerInput(Unit) {
                detectTapGestures(
                    onPress = { at ->
                        pressedSide = if (at.x < size.width / 2f) 1 else 2
                        tryAwaitRelease()
                        pressedSide = 0
                    },
                    onTap = { at -> if (at.x < size.width / 2f) openMenu() else toggleUi() }
                )
            }
    ) {
        Image(
            painter = painterResource(id = R.drawable.bl_client_icon),
            contentDescription = "BL-Client",
            contentScale = ContentScale.Crop,
            modifier = Modifier
                .align(Alignment.CenterStart)
                .padding(start = btn.heightDp.dp * 0.25f)
                .size(btn.heightDp.dp * 0.50f)
                .clip(RoundedCornerShape(8.dp))
        )
    }
}"""
if overlay_text.count(pill_anchor) != 1:
    raise SystemExit("BL Controls redesign: branded floating-menu button anchor missing")
overlay_text = overlay_text.replace(pill_anchor, pill_replacement, 1)
overlay_text = overlay_text.replace("tint = ControlLook.normalizeColor(btn.color)", "tint = 0")
control_overlay.write_text(overlay_text, encoding="utf-8")

# Apply the same branded icon and monochrome joystick in the on-screen layout editor preview.
gui_editor = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/CustomGuiEditorScreen.kt"
gui_text = gui_editor.read_text(encoding="utf-8")
for anchor, addition in (
    ("import androidx.compose.foundation.Canvas\n",
     "import androidx.compose.foundation.Canvas\nimport androidx.compose.foundation.Image\n"),
    ("import androidx.compose.ui.draw.alpha\n",
     "import androidx.compose.ui.draw.alpha\nimport androidx.compose.ui.draw.clip\n"),
    ("import androidx.compose.ui.graphics.Color\n",
     "import androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.layout.ContentScale\nimport androidx.compose.ui.res.painterResource\n"),
    ("import com.israadev.nuxlauncher.core.controls.ControlLayoutManager\n",
     "import com.israadev.nuxlauncher.R\nimport com.israadev.nuxlauncher.core.controls.ControlLayoutManager\n")
):
    if addition not in gui_text:
        if anchor not in gui_text:
            raise SystemExit("BL Controls redesign: layout-editor import anchor missing: " + anchor.strip())
        gui_text = gui_text.replace(anchor, addition, 1)

gui_text = gui_text.replace("tint = ControlLook.normalizeColor(btn.color), guide = true", "tint = 0, guide = true")
editor_box_anchor = """                    }
            )
        }

        // Panel Kembali, bar atas, dan pilihan tampilan: disembunyikan oleh tombol UI."""
editor_box_replacement = """                    }
            ) {
                if (btn.isMenuPill()) {
                    Image(
                        painter = painterResource(id = R.drawable.bl_client_icon),
                        contentDescription = "BL-Client",
                        contentScale = ContentScale.Crop,
                        modifier = Modifier
                            .align(Alignment.CenterStart)
                            .padding(start = btn.heightDp.dp * 0.25f)
                            .size(btn.heightDp.dp * 0.50f)
                            .clip(RoundedCornerShape(8.dp))
                    )
                }
            }
        }

        // Панель, верхняя строка и фильтр отображения: скрываются кнопкой UI."""
if gui_text.count(editor_box_anchor) != 1:
    raise SystemExit("BL Controls redesign: editor preview overlay insertion anchor missing")
gui_text = gui_text.replace(editor_box_anchor, editor_box_replacement, 1)

# Replace remaining Indonesian editor labels with clear Russian controls labels.
for old, new in (
    ('"Semua tombol"', '"Все кнопки"'),
    ('"Saat main"', '"Во время игры"'),
    ('"Saat menu"', '"В меню"'),
    ('"MODE IN-GAME · Geser tombol sesuai HUD game lalu klik SELESAI"', '"РЕЖИМ ИГРЫ · Размести кнопки по HUD и нажми «ГОТОВО»"'),
    ('"Reset Layout GUI?"', '"Сбросить раскладку кнопок?"'),
    ('"Semua posisi tombol dan kustomisasi akan dikembalikan ke tata letak awal standar AmberLauncher."', '"Позиции и настройки всех кнопок вернутся к исходной раскладке BL-Client."'),
    ('"BATAL"', '"ОТМЕНА"'),
    ('"RESET"', '"СБРОСИТЬ"'),
):
    gui_text = gui_text.replace(old, new)
gui_editor.write_text(gui_text, encoding="utf-8")

# Modern horizontal categories in the button editor; key assignment and macro handlers remain intact.
button_dialog = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/ControlButtonDialog.kt"
dialog_text = button_dialog.read_text(encoding="utf-8")
if "import androidx.compose.foundation.horizontalScroll" not in dialog_text:
    anchor = "import androidx.compose.foundation.background\n"
    if anchor not in dialog_text:
        raise SystemExit("BL Controls redesign: button-editor scroll import anchor missing")
    dialog_text = dialog_text.replace(anchor, anchor + "import androidx.compose.foundation.horizontalScroll\n", 1)

dialog_text = dialog_text.replace(
    'INFO("Umum", Icons.Outlined.Info),\n    SIZE("Ukuran", Icons.Outlined.OpenInFull),\n    STYLE("Gaya", Icons.Outlined.Palette),\n    ACTION("Aksi", Icons.Outlined.TouchApp),\n    MACRO("Makro", Icons.Outlined.Bolt)',
    'INFO("Общее", Icons.Outlined.Info),\n    SIZE("Размер", Icons.Outlined.OpenInFull),\n    STYLE("Стиль", Icons.Outlined.Palette),\n    ACTION("Клавиши", Icons.Outlined.TouchApp),\n    MACRO("Команды", Icons.Outlined.Bolt)'
)

old_dialog_tabs = """                Row(
                    modifier = Modifier
                        .weight(1f)
                        .fillMaxWidth()
                ) {
                    // Daftar tab
                    Column(
                        modifier = Modifier
                            .width(80.dp)
                            .fillMaxHeight()
                            .background(RailDark)
                            .verticalScroll(rememberScrollState())
                            .padding(6.dp),
                        verticalArrangement = Arrangement.spacedBy(4.dp)
                    ) {
                        tabs.forEach { item ->
                            RailTab(
                                tab = item,
                                selected = item == active,
                                marked = item == ControlButtonTab.MACRO && button.isMacro,
                                onClick = { onTabChange(item) }
                            )
                        }
                    }

                    // Isi tab; tiap tab mulai dari atas.
                    key(active) {
                        Column(
                            modifier = Modifier
                                .weight(1f)
                                .fillMaxHeight()
                                .verticalScroll(rememberScrollState())
                                .padding(10.dp),
                            verticalArrangement = Arrangement.spacedBy(8.dp)
                        ) {
                            TabIntro(introFor(active))
                            when (active) {
                                ControlButtonTab.INFO -> InfoTab(button, onUpdate, onShowModeChange)
                                ControlButtonTab.SIZE -> SizeTab(button, xRange, yRange, onUpdate)
                                ControlButtonTab.STYLE -> StyleTab(button, onUpdate)
                                ControlButtonTab.ACTION -> ActionTab(button, onUpdate, onPickKey)
                                ControlButtonTab.MACRO -> MacroTab(button, onUpdate, onPickKey, onOpenMacroBuilder)
                            }
                        }
                    }
                }
"""
new_dialog_tabs = """                // Horizontal tabs: information, size, appearance, key assignment and commands.
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .horizontalScroll(rememberScrollState())
                        .padding(horizontal = 10.dp, vertical = 7.dp),
                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    tabs.forEach { item ->
                        RailTab(
                            tab = item,
                            selected = item == active,
                            marked = item == ControlButtonTab.MACRO && button.isMacro,
                            onClick = { onTabChange(item) }
                        )
                    }
                }
                Divider()

                // The selected page owns the remaining space and scrolls independently.
                key(active) {
                    Column(
                        modifier = Modifier
                            .weight(1f)
                            .fillMaxWidth()
                            .verticalScroll(rememberScrollState())
                            .padding(10.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        TabIntro(introFor(active))
                        when (active) {
                            ControlButtonTab.INFO -> InfoTab(button, onUpdate, onShowModeChange)
                            ControlButtonTab.SIZE -> SizeTab(button, xRange, yRange, onUpdate)
                            ControlButtonTab.STYLE -> StyleTab(button, onUpdate)
                            ControlButtonTab.ACTION -> ActionTab(button, onUpdate, onPickKey)
                            ControlButtonTab.MACRO -> MacroTab(button, onUpdate, onPickKey, onOpenMacroBuilder)
                        }
                    }
                }
"""
if dialog_text.count(old_dialog_tabs) != 1:
    raise SystemExit("BL Controls redesign: vertical button-editor tabs not found exactly once")
dialog_text = dialog_text.replace(old_dialog_tabs, new_dialog_tabs, 1)

rail_start = dialog_text.find("@Composable\nprivate fun RailTab(")
rail_end = dialog_text.find("\n}\n", rail_start)
if rail_start < 0 or rail_end < 0:
    raise SystemExit("BL Controls redesign: tab component anchor missing")
rail_end += 3
new_rail = """@Composable
private fun RailTab(
    tab: ControlButtonTab,
    selected: Boolean,
    marked: Boolean,
    onClick: () -> Unit
) {
    val shape = RoundedCornerShape(11.dp)
    val foreground = if (selected) Color(0xFF101317) else Color(0xFFE9EDF1)
    Row(
        modifier = Modifier
            .clip(shape)
            .background(if (selected) Color(0xFFE9EDF1) else Color(0xFF171C22), shape)
            .border(1.dp, if (selected) Color.White else Color(0xFF343C46), shape)
            .clickable { onClick() }
            .padding(horizontal = 11.dp, vertical = 9.dp),
        horizontalArrangement = Arrangement.spacedBy(6.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Icon(
            imageVector = tab.icon,
            contentDescription = null,
            tint = foreground,
            modifier = Modifier.size(16.dp)
        )
        Text(
            text = tab.label,
            color = foreground,
            fontSize = 11.sp,
            fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis
        )
        if (marked) {
            Box(
                modifier = Modifier
                    .size(6.dp)
                    .background(if (selected) Color(0xFF101317) else Color(0xFFE9EDF1), CircleShape)
            )
        }
    }
}
"""
dialog_text = dialog_text[:rail_start] + new_rail + dialog_text[rail_end:]
button_dialog.write_text(dialog_text, encoding="utf-8")

# Redesign the keyboard / mouse key picker as a dark, horizontal-tabbed keycap panel.
key_picker = APP / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/NuxKeyPickerDialog.kt"
picker_text = key_picker.read_text(encoding="utf-8")
if "import androidx.compose.foundation.border" not in picker_text:
    anchor = "import androidx.compose.foundation.background\n"
    if anchor not in picker_text:
        raise SystemExit("BL Controls redesign: key-picker border import anchor missing")
    picker_text = picker_text.replace(anchor, anchor + "import androidx.compose.foundation.border\n", 1)

picker_text = picker_text.replace('listOf("Utama", "Navigasi & Numpad")', 'listOf("Основная", "Навигация")')
picker_text = picker_text.replace('listOf("Utama", "Navigasi & Numpad", "Mouse")', 'listOf("Основная", "Навигация", "Мышь")')
picker_text = picker_text.replace('title ?: if (comboMode) "Tombol kedua" else "Pilih tombol"', 'title ?: if (comboMode) "Вторая клавиша" else "Выбрать клавишу"')
picker_text = picker_text.replace('if (comboMode) "Ditekan bersamaan dengan tombol utama" else "Ketuk tombol yang diinginkan"',
                                  'if (comboMode) "Нажимается вместе с основной клавишей" else "Нажми нужную клавишу на раскладке"')
picker_text = picker_text.replace("private val KEY_SHAPE = RoundedCornerShape(10.dp)", "private val KEY_SHAPE = RoundedCornerShape(12.dp)")

picker_tab_start = picker_text.find("@Composable\nprivate fun PickerTab(")
picker_tab_end = picker_text.find("\n}\n", picker_tab_start)
if picker_tab_start < 0 or picker_tab_end < 0:
    raise SystemExit("BL Controls redesign: key-picker tab component missing")
picker_tab_end += 3
new_picker_tab = """@Composable
private fun PickerTab(
    number: String,
    title: String,
    selected: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    val shape = RoundedCornerShape(11.dp)
    val foreground = if (selected) Color(0xFF101317) else Color(0xFFF0F2F5)
    Row(
        modifier = modifier
            .height(40.dp)
            .clip(shape)
            .background(if (selected) Color(0xFFE9EDF1) else Color(0xFF171C22), shape)
            .border(1.dp, if (selected) Color.White else Color(0xFF343C46), shape)
            .clickable(onClick = onClick)
            .padding(horizontal = 12.dp),
        horizontalArrangement = Arrangement.Center,
        verticalAlignment = Alignment.CenterVertically
    ) {
        androidx.compose.material3.Text(
            text = number,
            color = foreground.copy(alpha = 0.72f),
            fontSize = 13.sp,
            fontWeight = FontWeight.Bold
        )
        Spacer(modifier = Modifier.width(6.dp))
        Text(
            text = title,
            color = foreground,
            fontSize = 12.sp,
            fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
            maxLines = 1
        )
    }
}
"""
picker_text = picker_text[:picker_tab_start] + new_picker_tab + picker_text[picker_tab_end:]
picker_text = picker_text.replace(
    ".background(if (current) NuxColors.Yellow else NuxColors.SurfaceElevated)",
    ".background(if (current) Color(0xFFE9EDF1) else Color(0xFF20262E))\n                .border(1.dp, if (current) Color.White else Color(0xFF343C46), KEY_SHAPE)"
)
picker_text = picker_text.replace(
    "color = if (current) NuxColors.Ink else NuxColors.DarkGray,",
    "color = if (current) Color(0xFF101317) else Color(0xFFF0F2F5),"
)
picker_text = picker_text.replace(
    ".background(if (current) NuxColors.Yellow else NuxColors.SurfaceElevated)\n            .clickable(onClick = onClick)",
    ".background(if (current) Color(0xFFE9EDF1) else Color(0xFF20262E))\n            .border(1.dp, if (current) Color.White else Color(0xFF343C46), KEY_SHAPE)\n            .clickable(onClick = onClick)"
)
picker_text = picker_text.replace(
    "color = if (current) NuxColors.Ink.copy(alpha = 0.7f) else NuxColors.GrayNeutral,",
    "color = if (current) Color(0xFF303741) else Color(0xFFB8C0CA),"
)
key_picker.write_text(picker_text, encoding="utf-8")

# Refine the floating editor toolbar and keep its controls on one horizontal row.
toolbar = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/ControlEditorToolbar.kt"
toolbar_text = toolbar.read_text(encoding="utf-8")
toolbar_text = toolbar_text.replace("private val ButtonShape = RoundedCornerShape(10.dp)", "private val ButtonShape = RoundedCornerShape(12.dp)")
toolbar_text = toolbar_text.replace("private val BarShape = RoundedCornerShape(14.dp)", "private val BarShape = RoundedCornerShape(18.dp)")
toolbar_text = toolbar_text.replace(".size(34.dp)", ".size(40.dp)")
toolbar_text = toolbar_text.replace("Tr.t(\"Geser panel\")", "Tr.t(\"Переместить панель\")")
toolbar_text = toolbar_text.replace("Tr.t(\"Tambah tombol baru\")", "Tr.t(\"Добавить кнопку\")")
toolbar_text = toolbar_text.replace("Tr.t(\"Tambah joystick\")", "Tr.t(\"Добавить джойстик\")")
toolbar_text = toolbar_text.replace("Tr.t(\"Reset\")", "Tr.t(\"Сбросить\")")
toolbar_text = toolbar_text.replace("Tr.t(\"Simpan\")", "Tr.t(\"Сохранить\")")
toolbar.write_text(toolbar_text, encoding="utf-8")


# ---------------------------------------------------------------------------
# BL-Client 0.8.9: horizontal editor navigation and direct overlay resize grip.
# ---------------------------------------------------------------------------
# Force the button-properties navigation to be a horizontal scrolling strip.
# This is deliberately applied after the older redesign block so a source
# layout change cannot silently restore the left vertical rail.
button_dialog = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/ControlButtonDialog.kt"
dialog_text = button_dialog.read_text(encoding="utf-8")
if "Horizontal tabs: information, size, appearance" not in dialog_text:
    start = dialog_text.find("            Column(modifier = Modifier.fillMaxSize()) {")
    end = dialog_text.find("\n                Divider()", start)
    if start < 0 or end < 0:
        raise SystemExit("BL Controls 0.8.9: button properties layout anchor missing")
    segment = dialog_text[start:end]
    rail_start = segment.find("                Row(")
    if rail_start < 0:
        raise SystemExit("BL Controls 0.8.9: vertical button tab rail missing")
    # Replace the first weighted row (left rail + page) with a top horizontal
    # tab strip and a vertically scrollable page below it.
    row_end = segment.find("\n                }\n", segment.find("                    key(active)", rail_start))
    if row_end < 0:
        raise SystemExit("BL Controls 0.8.9: button page end anchor missing")
    row_end += len("\n                }")
    replacement = """                // Горизонтальная навигация редактора кнопки.
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .horizontalScroll(rememberScrollState())
                        .padding(horizontal = 10.dp, vertical = 7.dp),
                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    tabs.forEach { item ->
                        RailTab(
                            tab = item,
                            selected = item == active,
                            marked = item == ControlButtonTab.MACRO && button.isMacro,
                            onClick = { onTabChange(item) }
                        )
                    }
                }
                Divider()
                key(active) {
                    Column(
                        modifier = Modifier
                            .weight(1f)
                            .fillMaxWidth()
                            .verticalScroll(rememberScrollState())
                            .padding(10.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        TabIntro(introFor(active))
                        when (active) {
                            ControlButtonTab.INFO -> InfoTab(button, onUpdate, onShowModeChange)
                            ControlButtonTab.SIZE -> SizeTab(button, xRange, yRange, onUpdate)
                            ControlButtonTab.STYLE -> StyleTab(button, onUpdate)
                            ControlButtonTab.ACTION -> ActionTab(button, onUpdate, onPickKey)
                            ControlButtonTab.MACRO -> MacroTab(button, onUpdate, onPickKey, onOpenMacroBuilder)
                        }
                    }
                }"""
    segment = segment[:rail_start] + replacement + segment[row_end:]
    dialog_text = dialog_text[:start] + segment + dialog_text[end:]
    button_dialog.write_text(dialog_text, encoding="utf-8")

# Add a draggable bottom-right resize grip to each selected on-screen control.
# The gesture updates the same widthDp/heightDp values used by the game overlay,
# so the control is stretched live and its dimensions are saved by the existing
# layout-save action.
gui_editor = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/CustomGuiEditorScreen.kt"
gui_text = gui_editor.read_text(encoding="utf-8")
if "BL_OVERLAY_RESIZE_GRIP" not in gui_text:
    anchor = """                    .pointerInput(btn.id, screenWidthPx, screenHeightPx) {
                        // Pusat tombol menurut jari, sebelum ditempelkan ke grid."""
    if gui_text.count(anchor) != 1:
        raise SystemExit("BL Controls 0.8.9: button drag gesture anchor missing")
    # Add a second gesture modifier to the selected button's corner. It is
    # implemented as a child grip below, outside the existing move gesture.
    # The earlier branding pass already turned this Box into a content container for the BL icon.
    # Insert the resize grip alongside that icon, inside the existing Box content lambda.
    close_anchor = """                }
            }
        }

        // Панель, верхняя строка и фильтр отображения: скрываются кнопкой UI."""
    if gui_text.count(close_anchor) != 1:
        raise SystemExit("BL Controls 0.8.9: selected button Box content end anchor missing")
    close_replacement = """                }
                // BL_OVERLAY_RESIZE_GRIP: drag the corner to stretch the selected control.
                if (isSelected) {
                    Box(
                        modifier = Modifier
                            .align(Alignment.BottomEnd)
                            .size(25.dp)
                            .background(Color(0xFFE9EDF1), RoundedCornerShape(topStart = 9.dp))
                            .border(1.dp, Color(0xFF101317), RoundedCornerShape(topStart = 9.dp))
                            .pointerInput(btn.id, density) {
                                detectDragGestures(
                                    onDrag = { change, dragAmount ->
                                        change.consume()
                                        val dx = with(density) { dragAmount.x.toDp().value }.toInt()
                                        val dy = with(density) { dragAmount.y.toDp().value }.toInt()
                                        buttonsList = buttonsList.map { current ->
                                            if (current.id != btn.id) current else {
                                                val minSize = if (current.isJoystick) 64 else 24
                                                val nextWidth = (current.widthDp + dx).coerceIn(minSize, 720)
                                                val nextHeight = (current.heightDp + dy).coerceIn(minSize, 520)
                                                current.copy(
                                                    widthDp = nextWidth,
                                                    heightDp = nextHeight,
                                                    cornerRadiusDp = if (current.isJoystick) nextWidth / 2 else current.cornerRadiusDp
                                                )
                                            }
                                        }
                                    }
                                )
                            },
                        contentAlignment = Alignment.Center
                    ) {
                        Text(
                            "↘",
                            color = Color(0xFF101317),
                            fontSize = 14.sp,
                            fontWeight = FontWeight.Black
                        )
                    }
                }
            }
        }

        // Панель, верхняя строка и фильтр отображения: скрываются кнопкой UI."""
    gui_text = gui_text.replace(close_anchor, close_replacement, 1)
    gui_editor.write_text(gui_text, encoding="utf-8")


# ---------------------------------------------------------------------------
# BL-Client 0.9.0: replace the legacy touch-control appearance with new BL keycaps.
# Input mappings, control positions, sizes, macros, joystick movement and saving
# remain unchanged; only the drawing primitives are replaced.
# ---------------------------------------------------------------------------
control_skin = APP / "src/main/java/com/israadev/nuxlauncher/ui/control/ControlSkin.kt"
control_text = control_skin.read_text(encoding="utf-8")

def replace_kotlin_region(source, start_marker, end_marker, replacement, label):
    start = source.find(start_marker)
    end = source.find(end_marker, start + len(start_marker)) if start >= 0 else -1
    if start < 0 or end < 0 or end <= start:
        raise SystemExit(f"{label}: Kotlin source markers not found")
    return source[:start] + replacement.rstrip() + "\n\n" + source[end:]

new_button_base = r'''private fun DrawScope.drawButtonBase(spec: SkinSpec, pressed: Boolean, selected: Boolean) {
    val w = size.width
    val h = size.height
    val opacity = spec.opacity.coerceIn(0.1f, 1f)
    val fade = if (spec.system) 1f else spec.fade.coerceIn(0f, 1f)
    val radius = min(spec.cornerDp.dp.toPx(), min(w, h) / 2f)

    if (fade <= 0f && !selected) {
        if (spec.guide) drawGuideOutline(radius, 0.55f)
        return
    }

    val background = when {
        pressed -> Color(0xFFE9EDF1).copy(alpha = 0.94f * fade)
        selected -> Color(0xFFE9EDF1).copy(alpha = 0.15f)
        spec.system -> Color(0xE610141A).copy(alpha = 0.90f)
        else -> Color(0xD90D131B).copy(alpha = (0.62f + 0.28f * opacity) * fade)
    }
    val edge = when {
        selected -> Color.White.copy(alpha = 0.96f)
        pressed -> Color.White.copy(alpha = 0.98f)
        spec.system -> Color.White.copy(alpha = 0.48f)
        else -> Color(0xFFE9EDF1).copy(alpha = (0.22f + 0.18f * opacity) * fade)
    }
    val strokeWidth = (if (selected) 2.0f else if (spec.primary) 1.45f else 1.15f).dp.toPx()

    if (spec.cornerMask == ControlCorners.ALL) {
        drawRoundRect(color = background, cornerRadius = CornerRadius(radius))
        drawRoundRect(
            color = edge,
            topLeft = Offset(strokeWidth / 2f, strokeWidth / 2f),
            size = Size(w - strokeWidth, h - strokeWidth),
            cornerRadius = CornerRadius(max(radius - strokeWidth / 2f, 0f)),
            style = Stroke(width = strokeWidth)
        )
        if (!pressed && !spec.system && w > 12.dp.toPx() && h > 12.dp.toPx()) {
            val inset = 2.5f.dp.toPx()
            drawRoundRect(
                color = Color.White.copy(alpha = 0.055f * fade),
                topLeft = Offset(inset, inset),
                size = Size((w - inset * 2f).coerceAtLeast(0f), (h - inset * 2f).coerceAtLeast(0f)),
                cornerRadius = CornerRadius(max(radius - inset, 0f)),
                style = Stroke(width = 0.7f.dp.toPx())
            )
        }
    } else {
        drawMaskedRect(background, radius, spec.cornerMask, 0f, Fill)
        drawMaskedRect(edge, radius, spec.cornerMask, strokeWidth / 2f, Stroke(width = strokeWidth))
    }

    if (selected) {
        val outer = 3.dp.toPx()
        drawRoundRect(
            color = Color.White.copy(alpha = 0.18f),
            topLeft = Offset(outer, outer),
            size = Size((w - outer * 2f).coerceAtLeast(0f), (h - outer * 2f).coerceAtLeast(0f)),
            cornerRadius = CornerRadius(max(radius - outer, 0f)),
            style = Stroke(width = 0.8f.dp.toPx())
        )
    }
}'''

new_joystick = r'''fun DrawScope.drawControlJoystick(
    opacity: Float,
    knob: Offset,
    touching: Boolean,
    sprint: Boolean,
    selected: Boolean = false,
    tint: Int = 0,
    guide: Boolean = false
) {
    val fade = ControlLook.fade(opacity)
    val center = Offset(size.width / 2f, size.height / 2f)
    val radius = min(size.width, size.height) / 2f
    if (fade <= 0f && !selected) {
        if (guide) drawJoystickGuide(center, radius, 0.55f)
        return
    }

    val level = opacity.coerceIn(0.1f, 1f)
    val outlineWidth = (if (selected || sprint) 2.0f else 1.25f).dp.toPx()
    val baseColor = Color(0xD90D131B).copy(alpha = (0.64f + 0.25f * level) * fade)
    val outlineColor = when {
        selected || sprint -> Color.White.copy(alpha = 0.96f)
        touching -> Color.White.copy(alpha = 0.88f)
        else -> Color(0xFFE9EDF1).copy(alpha = (0.26f + 0.16f * level) * fade)
    }

    drawCircle(color = baseColor, radius = radius, center = center)
    drawCircle(
        color = outlineColor,
        radius = radius - outlineWidth / 2f,
        center = center,
        style = Stroke(width = outlineWidth)
    )
    drawCircle(
        color = Color.White.copy(alpha = 0.075f * fade),
        radius = radius * 0.70f,
        center = center,
        style = Stroke(width = 0.8f.dp.toPx())
    )

    // Four small direction markers replace the old heavy arrows around the joystick.
    val markerRadius = max(radius * 0.035f, 1.2f.dp.toPx())
    val markerDistance = radius * 0.79f
    val markerColor = Color.White.copy(alpha = (if (touching) 0.72f else 0.34f) * fade)
    drawCircle(markerColor, markerRadius, Offset(center.x, center.y - markerDistance))
    drawCircle(markerColor, markerRadius, Offset(center.x + markerDistance, center.y))
    drawCircle(markerColor, markerRadius, Offset(center.x, center.y + markerDistance))
    drawCircle(markerColor, markerRadius, Offset(center.x - markerDistance, center.y))

    val knobCenter = center + knob
    val knobRadius = radius * 0.35f
    val knobFill = if (touching || sprint) {
        Color(0xFFE9EDF1).copy(alpha = 0.94f * fade)
    } else {
        Color(0xFF202833).copy(alpha = 0.96f * fade)
    }
    val knobEdge = if (touching || sprint) {
        Color.White.copy(alpha = 0.98f)
    } else {
        Color.White.copy(alpha = 0.58f * fade)
    }
    drawCircle(color = Color.Black.copy(alpha = 0.20f * fade), radius = knobRadius * 1.12f, center = knobCenter)
    drawCircle(color = knobFill, radius = knobRadius, center = knobCenter)
    drawCircle(
        color = knobEdge,
        radius = knobRadius - 0.7f.dp.toPx(),
        center = knobCenter,
        style = Stroke(width = 1.35f.dp.toPx())
    )

    if (sprint) {
        val glyphSize = knobRadius * 1.05f
        drawControlIcon("chev_up", knobCenter.x, knobCenter.y - glyphSize * 0.16f, glyphSize, ControlSkin.Ink)
        drawControlIcon("chev_up", knobCenter.x, knobCenter.y + glyphSize * 0.16f, glyphSize, ControlSkin.Ink)
    }
    if (guide && !selected && fade < 1f) drawJoystickGuide(center, radius, 0.55f * (1f - fade))
}'''

control_text = replace_kotlin_region(
    control_text,
    "private fun DrawScope.drawButtonBase(spec: SkinSpec, pressed: Boolean, selected: Boolean) {",
    "/** Persegi dengan hanya sudut yang ada di [mask] yang dibulatkan, dimasukkan [inset] dari tepi (untuk garis tepi). */",
    new_button_base,
    "BL 0.9.0 keycap design"
)
control_text = replace_kotlin_region(
    control_text,
    "fun DrawScope.drawControlJoystick(",
    "\nprivate fun DrawScope.drawJoystickGuide(",
    new_joystick,
    "BL 0.9.0 joystick design"
)
control_skin.write_text(control_text, encoding="utf-8")
print("BL-Client 0.9.0 new monochrome touch controls applied.")

print("BL-Client 0.8.9: horizontal button editor and live overlay resize grip applied.")

print("BL-Client 0.8.8 vertical controls, separate mod-key page, branded overlay and redesigned key editor applied.")

# Final UI replacements for the version-specific launch background and centered load message.
loading_overlay_source = ROOT / "BL-CLIENT-ANDROID/BLGameLoadingOverlay.kt"
loading_overlay_target = APP / "src/main/java/com/israadev/nuxlauncher/ui/components/GameLoadingOverlay.kt"
if not loading_overlay_source.is_file():
    raise SystemExit(f"BL-Client version loading screen source missing: {loading_overlay_source}")
shutil.copy2(loading_overlay_source, loading_overlay_target)




# ---------------------------------------------------------------------------
# BL-Client 1.0: redesigned landscape in-game menu with finger-friendly input.
# This runs last so earlier upstream/branding patches cannot restore the old rail.
# ---------------------------------------------------------------------------
game_menu = APP / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/GameMenuSheet.kt"
menu_text = game_menu.read_text(encoding="utf-8")

def bl_menu_replace(source, old, new, label):
    if old not in source:
        raise SystemExit(f"BL-Client game menu redesign anchor missing: {label}")
    if source.count(old) != 1:
        raise SystemExit(f"BL-Client game menu redesign anchor is not unique: {label}")
    return source.replace(old, new, 1)

# Wide centered card: room for a proper navigation rail and larger touch targets.
# The first fractionWidthCapped modifier belongs to the in-game panel.
menu_text, panel_width_changes = re.subn(
    r"\.fractionWidthCapped\([^)]*\)",
    ".fractionWidthCapped(0.88f, 760.dp)",
    menu_text,
    count=1
)
if panel_width_changes != 1:
    raise SystemExit("BL-Client game menu redesign: panel width modifier not found")
menu_text = menu_text.replace(".fillMaxHeight(0.92f)", ".fillMaxHeight(0.90f)", 1)
menu_text = menu_text.replace(
    ".padding(start = 12.dp, end = 12.dp, top = 10.dp, bottom = 10.dp)",
    ".padding(start = 16.dp, end = 16.dp, top = 14.dp, bottom = 14.dp)",
    1
)
menu_text = menu_text.replace('text = "МЕНЮ BL-CLIENT",', 'text = "ИГРОВОЕ МЕНЮ",', 1)

# Replace the tiny bottom tab strip with a left navigation rail; the page bodies keep
# their existing settings, shortcuts, recorder and actions.
old_body_start = """                // Isi halaman yang sedang dibuka; pindah halaman lewat tab di dasar panel.
                // key: pindah halaman mengosongkan susunan lama dan mulai gulir dari atas.
                key(current) {
                    Column(
                        modifier = Modifier
                            .weight(1f)
                            .fillMaxWidth()
                            .padding(top = 8.dp)
                            .verticalScroll(rememberScrollState())
                    ) {"""
new_body_start = """                // Navigation and page content are side by side for landscape play.
                // Every navigation item is a Compose clickable target and accepts finger taps.
                Row(
                    modifier = Modifier
                        .weight(1f)
                        .fillMaxWidth()
                        .padding(top = 14.dp),
                    horizontalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    MenuSideRail(
                        pages = pages,
                        selected = current,
                        onSelect = { page = it },
                        modifier = Modifier.width(128.dp).fillMaxHeight()
                    )
                    // key: changing pages resets the scroll position of the page body.
                    key(current) {
                        Column(
                            modifier = Modifier
                                .weight(1f)
                                .fillMaxHeight()
                                .clip(RoundedCornerShape(18.dp))
                                .background(c.container)
                                .padding(horizontal = 14.dp, vertical = 12.dp)
                                .verticalScroll(rememberScrollState())
                        ) {"""
menu_text = bl_menu_replace(menu_text, old_body_start, new_body_start, "navigation rail and page body")

old_bottom_nav = """                // Tab halaman di dasar panel (pengganti rel samping): ikon dengan label kecil di bawahnya.
                Spacer(modifier = Modifier.height(6.dp))
                MenuTabBar(pages = pages, selected = current, onSelect = { page = it })"""
menu_text = bl_menu_replace(menu_text, old_bottom_nav, "                }", "remove old bottom navigation")

# Make all player-facing menu text Russian and consistent with BL-Client.
translations = {
    'HOME("Главная", "home")': 'HOME("Главная", "home")',
    'DISPLAY("Экран", "eye")': 'DISPLAY("Внешний вид", "eye")',
    'CONTROLS("Управление", "sliders")': 'CONTROLS("Управление", "sliders")',
    'GYRO("Гироскоп", "target")': 'GYRO("Гироскоп", "target")',
    'RECORD("Запись", "record")': 'RECORD("Запись", "record")',
    'MenuKey("ESC", "Jeda",': 'MenuKey("ESC", "Пауза",',
    'MenuKey("/", "Perintah",': 'MenuKey("/", "Команда",',
    'MenuKey("TAB", "Pemain",': 'MenuKey("TAB", "Игроки",',
    'MenuKey("F1", "Sembunyi HUD",': 'MenuKey("F1", "Скрыть HUD",',
    'MenuKey("F2", "Tangkapan",': 'MenuKey("F2", "Скриншот",',
    'text = "Keyboard",': 'text = "Клавиатура",',
    'label = "Keyboard",': 'label = "Клавиатура",',
    'label = "Tombol",': 'label = "Кнопки",',
    'label = "Atur tombol",': 'label = "Настроить",',
    '"Pintasan tombol"': '"БЫСТРЫЕ КЛАВИШИ"',
    '"Resolusi"': '"РАЗРЕШЕНИЕ"',
    '"Resolusi render"': '"Разрешение рендера"',
    '"Hemat 50%"': '"Экономия 50%"',
    '"Seimbang 75%"': '"Баланс 75%"',
    '"Penuh 100%"': '"Полное 100%"',
    '"Ukuran kustom ': '"Пользовательское разрешение ',
    ' sedang dipakai. ': ' сейчас используется. ',
    'Geser slider atau pilih preset untuk kembali ke skala persen.': 'Переместите ползунок или выберите профиль, чтобы вернуться к масштабу в процентах.',
    'Turunkan resolusi bila FPS rendah atau HP terasa panas.': 'Снизьте разрешение, если FPS низкий или телефон нагревается.',
    '"Di layar"': '"НА ЭКРАНЕ"',
    '"Tampilkan FPS dan RAM"': '"Показывать FPS и RAM"',
    '"Angka FPS dan pemakaian RAM di sudut layar game"': '"Показатели FPS и использования RAM в углу экрана."',
    '"Pin FPS di layar"': '"Закрепить FPS на экране"',
    '"Tetap tampil saat tombol layar disembunyikan"': '"Показывать FPS, даже когда экранные кнопки скрыты."',
    '"Abaikan notch"': '"Игнорировать вырез экрана"',
    '"Layar game diperluas sampai ke bawah notch. Matikan kalau sebagian game tertutup notch."': '"Игровая область расширяется под вырез. Отключите, если часть интерфейса перекрывается."',
    '"Kamera dan kursor"': '"КАМЕРА И КУРСОР"',
    '"Kecepatan kamera"': '"Чувствительность камеры"',
    '"Kecepatan kursor"': '"Скорость курсора"',
    '"Ukuran kursor virtual"': '"Размер виртуального курсора"',
    '"Mode sentuh"': '"СЕНСОРНОЕ УПРАВЛЕНИЕ"',
    'listOf("Geser", "Ketuk")': 'listOf("Свайп", "Нажатие")',
    'Geser: layar jadi trackpad. Ketuk: jari langsung jadi kursor.': 'Свайп — экран работает как тачпад. Нажатие — касание сразу перемещает курсор.',
    '"Gestur tombol"': '"ЖЕСТЫ КНОПОК"',
    '"Geser kamera dari tombol"': '"Поворачивать камеру кнопками"',
    'Tahan tombol pukul atau lompat lalu geser jari untuk memutar kamera. Matikan untuk PvP.': 'Удерживайте кнопку атаки или прыжка и ведите палец, чтобы поворачивать камеру. Отключите для PvP.',
    '"Geser antar tombol"': '"Переход между кнопками"',
    'Geser jari dari W ke D untuk menekan tombol yang dilewati tanpa mengangkat jari.': 'Проводите пальцем с W на D, чтобы нажимать промежуточные кнопки без отрыва пальца.',
    '"Tombol layar"': '"ЭКРАННЫЕ КНОПКИ"',
    '"Opasitas tombol"': '"Прозрачность кнопок"',
    '"Pukul lewat layar"': '"Атака касанием"',
    'Ketuk atau tahan area kosong layar untuk memukul. Matikan supaya menggeser kamera tidak ikut memukul.': 'Коснитесь или удерживайте свободную область экрана для атаки. Отключите, чтобы поворот камеры не вызывал атаку.',
    '"Hotbar sentuh"': '"Сенсорная панель слотов"',
    'Ketuk hotbar di bagian bawah layar untuk memilih slot.': 'Касайтесь панели внизу экрана, чтобы выбирать слот.',
    '"Preview ketikan"': '"Предпросмотр ввода"',
    'Huruf yang kamu ketik tampil di bar kecil di atas keyboard layar supaya bisa diperiksa sebelum dikirim.': 'Введённые символы отображаются над экранной клавиатурой перед отправкой.',
    '"Mouse fisik"': '"ФИЗИЧЕСКАЯ МЫШЬ"',
    '"Kecepatan kursor mouse"': '"Скорость курсора мыши"',
    '"Kecepatan kamera mouse"': '"Скорость камеры мышью"',
    'Hanya untuk mouse yang disambungkan ke HP. 100% = sama dengan kecepatan di atas.': 'Только для мыши, подключённой к телефону. 100% — стандартная скорость.',
    '"Kamera dengan gyro"': '"КАМЕРА С ГИРОСКОПОМ"',
    'HP ini tidak punya sensor gyro, jadi fitur ini tidak bisa dipakai.': 'На устройстве нет гироскопа, поэтому эта функция недоступна.',
    'Putar kamera dengan menggerakkan HP. Hanya aktif saat bermain, bukan di menu.': 'Поворачивайте камеру движением телефона. Гироскоп работает только во время игры.',
    '"Sensitivitas gyro"': '"Чувствительность гироскопа"',
    '"Kehalusan gyro"': '"Сглаживание гироскопа"',
    'HP ini tidak punya gyro asli, jadi gerakannya dihitung dari sensor lain dan bisa terasa sedikit tertunda. Kehalusan tinggi meredam goyangan; turunkan bila terasa berat.': 'Гироскоп программный: движение рассчитывается по другим датчикам и может немного запаздывать. Высокое сглаживание уменьшает дрожание.',
    '"Balik atas-bawah"': '"Инвертировать вертикаль"',
    'Condongkan HP ke atas untuk melihat ke bawah.': 'Наклоняйте телефон вверх, чтобы смотреть вниз.',
    '"Rekaman"': '"ЗАПИСЬ ЭКРАНА"',
    '"Kualitas"': '"КАЧЕСТВО"',
    '"Kualitas rekaman layar"': '"Качество записи экрана"',
    'listOf("Hemat", "Ringan", "Tajam")': 'listOf("Эконом", "Среднее", "Высокое")',
    'Hemat 540p, Ringan 720p, Tajam 1080p. Makin kecil makin ringan untuk HP.': 'Эконом — 540p, среднее — 720p, высокое — 1080p. Чем ниже качество, тем меньше нагрузка на телефон.',
    '"FPS rekaman"': '"FPS записи"',
    '30 fps jauh lebih ringan. 60 fps hanya untuk HP yang kuat.': '30 FPS заметно легче для телефона. 60 FPS используйте только при достаточной производительности.',
    'Perubahan berlaku di rekaman berikutnya.': 'Изменения применятся к следующей записи.',
    '"Keluar game"': '"Выйти из игры"',
    '"Berhenti merekam"': '"Остановить запись"',
    '"Rekam layar"': '"Запись экрана"',
    '"Ketuk untuk mulai"': '"Нажмите, чтобы начать"',
    '"Isi rekaman"': '"Что записывать"',
    'listOf("Game saja", "Dengan tombol")': 'listOf("Только игру", "С кнопками")',
    'Rekaman dijeda selama menu terbuka dan lanjut otomatis saat menu ditutup.': 'Запись ставится на паузу при открытом меню и продолжается после его закрытия.',
    'Tombol layar ikut terekam di video.': 'Экранные кнопки попадут в видео.',
    'Tombol layar disembunyikan dari video (tetap bisa disentuh).': 'Экранные кнопки не попадут в видео, но останутся доступными для нажатий.'
}
for old, new in translations.items():
    menu_text = menu_text.replace(old, new)

# Larger targets and more readable typography across the menu header and quick actions.
menu_text = menu_text.replace('.height(32.dp)\n            .clip(CircleShape)', '.height(44.dp)\n            .clip(CircleShape)', 1)
menu_text = menu_text.replace('.width(38.dp)\n                .amberTap(onClose)', '.width(48.dp)\n                .amberTap(onClose)', 1)
menu_text = menu_text.replace('.size(30.dp)\n            .clip(CircleShape)', '.size(42.dp)\n            .clip(CircleShape)', 1)
menu_text = menu_text.replace('.height(46.dp)\n            .clip(RoundedCornerShape(12.dp))', '.height(64.dp)\n            .clip(RoundedCornerShape(16.dp))', 1)
menu_text = menu_text.replace('AmberIcon(icon, 17.dp, if (active)', 'AmberIcon(icon, 21.dp, if (active)', 1)
menu_text = menu_text.replace('fontSize = 10.sp,\n            maxLines = 1,\n            overflow = TextOverflow.Ellipsis\n        )\n    )\n}', 'fontSize = 11.sp,\n            fontWeight = FontWeight.Medium,\n            maxLines = 1,\n            overflow = TextOverflow.Ellipsis\n        )\n    )\n}', 1)
menu_text = menu_text.replace('.height(36.dp)\n            .clip(RoundedCornerShape(10.dp))', '.height(50.dp)\n            .clip(RoundedCornerShape(14.dp))', 1)
menu_text = menu_text.replace('fontSize = 12.sp,\n            fontWeight = FontWeight.SemiBold,', 'fontSize = 13.sp,\n            fontWeight = FontWeight.SemiBold,', 1)
menu_text = menu_text.replace('fontSize = 9.5.sp,', 'fontSize = 10.5.sp,', 1)
menu_text = menu_text.replace('.height(36.dp)\n            .clip(CircleShape)', '.height(48.dp)\n            .clip(CircleShape)', 1)

# Add a real touch-first side rail; amberTap is implemented with Compose clickable,
# so taps work for fingers, mouse and controller focus.
side_rail = """@Composable
private fun MenuSideRail(
    pages: List<MenuPage>,
    selected: MenuPage,
    onSelect: (MenuPage) -> Unit,
    modifier: Modifier = Modifier
) {
    val c = rememberMenuPalette()
    Column(
        modifier = modifier
            .clip(RoundedCornerShape(18.dp))
            .background(c.container)
            .padding(8.dp)
            .verticalScroll(rememberScrollState()),
        verticalArrangement = Arrangement.spacedBy(7.dp)
    ) {
        Text(
            text = "РАЗДЕЛЫ",
            color = c.onSurfaceVariant,
            fontSize = 10.sp,
            fontWeight = FontWeight.Bold,
            modifier = Modifier.padding(start = 9.dp, top = 5.dp, bottom = 2.dp)
        )
        pages.forEach { item ->
            val active = item == selected
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(48.dp)
                    .clip(RoundedCornerShape(14.dp))
                    .background(if (active) c.containerHigh else Color.Transparent)
                    .amberTap { onSelect(item) }
                    .padding(horizontal = 9.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Box(
                    modifier = Modifier
                        .size(36.dp)
                        .clip(RoundedCornerShape(11.dp))
                        .background(if (active) c.primaryContainer else Color.Transparent),
                    contentAlignment = Alignment.Center
                ) {
                    AmberIcon(
                        item.icon,
                        19.dp,
                        if (active) c.onPrimaryContainer else c.onSurfaceVariant
                    )
                }
                Spacer(modifier = Modifier.width(8.dp))
                Text(
                    text = item.label,
                    color = if (active) c.onSurface else c.onSurfaceVariant,
                    fontSize = 11.5.sp,
                    fontWeight = if (active) FontWeight.SemiBold else FontWeight.Medium,
                    maxLines = 2,
                    lineHeight = 14.sp,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.weight(1f)
                )
            }
        }
        Spacer(modifier = Modifier.height(4.dp))
        Text(
            text = "КАСАНИЕ  •  МЫШЬ",
            color = c.onSurfaceVariant,
            fontSize = 9.sp,
            fontWeight = FontWeight.Medium,
            modifier = Modifier.padding(start = 8.dp, bottom = 5.dp)
        )
    }
}

"""
rail_anchor = "@Composable\nprivate fun RightPanelHandle(onShow: () -> Unit) {"
if menu_text.count(rail_anchor) != 1:
    raise SystemExit("BL-Client menu side rail insertion anchor mismatch")
menu_text = menu_text.replace(rail_anchor, side_rail + rail_anchor, 1)

game_menu.write_text(menu_text, encoding="utf-8")

# Use a fixed monochrome palette and increase touch hit areas in the reusable menu controls.
menu_parts = APP / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/GameMenuParts.kt"
parts_text = menu_parts.read_text(encoding="utf-8")
parts_text = bl_menu_replace(
    parts_text,
    "    val surface: Color = lerp(Color(0xFF111116), accent, 0.06f)\n    val container: Color = lerp(Color(0xFF1A1A21), accent, 0.08f)\n    val containerHigh: Color = lerp(Color(0xFF24242D), accent, 0.10f)\n    val onSurface: Color = AmberUi.Text\n    val onSurfaceVariant: Color = AmberUi.TextDim\n    val outline: Color = Color(0x3DFFFFFF)\n    val outlineVariant: Color = Color(0x1FFFFFFF)\n\n    /** Isian saklar nyala; sedikit lebih terang dari aksen supaya terlihat di atas permukaan gelap. */\n    val primary: Color = lerp(accent, accentSoft, 0.2f)\n    val onPrimary: Color = Color.White\n    val primaryContainer: Color = lerp(containerHigh, accent, 0.42f)\n    val onPrimaryContainer: Color = accentSoft\n\n    /** Warna terang untuk bagian terisi penggeser dan angka nilainya. */\n    val accentSoft: Color = accentSoft",
    "    val surface: Color = Color(0xFF0D1015)\n    val container: Color = Color(0xFF171C23)\n    val containerHigh: Color = Color(0xFF242B34)\n    val onSurface: Color = Color(0xFFF3F5F7)\n    val onSurfaceVariant: Color = Color(0xFFABB4BF)\n    val outline: Color = Color(0x42FFFFFF)\n    val outlineVariant: Color = Color(0x24FFFFFF)\n\n    /** Monochrome highlight: bright silver for enabled controls and selected items. */\n    val primary: Color = Color(0xFFE2E6EB)\n    val onPrimary: Color = Color(0xFF101419)\n    val primaryContainer: Color = Color(0xFF343E49)\n    val onPrimaryContainer: Color = Color(0xFFF5F7F9)\n\n    /** Light track fill and value text for touch sliders. */\n    val accentSoft: Color = Color(0xFFE2E6EB)",
    "monochrome menu palette"
)
parts_text = parts_text.replace("val errorContainer: Color = Color(0xFF3B1F22)", "val errorContainer: Color = Color(0xFF352326)")
parts_text = parts_text.replace("val onErrorContainer: Color = Color(0xFFFFB4B6)", "val onErrorContainer: Color = Color(0xFFF1B9BC)")
parts_text = parts_text.replace(".padding(vertical = 8.dp),\n        verticalAlignment = Alignment.CenterVertically", ".padding(vertical = 12.dp),\n        verticalAlignment = Alignment.CenterVertically", 1)
parts_text = parts_text.replace(".height(28.dp)\n            // D-pad kiri/kanan", ".height(44.dp)\n            // D-pad kiri/kanan", 1)
parts_text = parts_text.replace(".height(30.dp)\n            .clip(CircleShape)", ".height(42.dp)\n            .clip(CircleShape)", 1)
menu_parts.write_text(parts_text, encoding="utf-8")

print("BL-Client 1.0 redesigned the in-game menu and expanded touch targets.");

# ---------------------------------------------------------------------------
# BL-Client 1.1: personalized Minecraft loading scene, clearer touch controls,
# editable control shapes/colors, and animated modular game menu.
# This final pass runs after all inherited patches and is reproducible in CI.
# ---------------------------------------------------------------------------
def bl_1_1_replace_once(source, old, new, label):
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one source anchor, found {count}")
    return source.replace(old, new, 1)


# Bundle a decodable landscape image for the custom startup splash.
# The old bl_loading_background.jpg in the repo is a damaged JPEG; stage 1.0.13
# validates and installs the known-good BOUNTY landscape resource instead.
loading_background_source = ROOT / "BL-CLIENT-ANDROID/assets/bl_minecraft_world.webp"
loading_background_target = APP / "src/main/res/drawable-nodpi/bl_loading_background.webp"
if not loading_background_source.is_file():
    raise SystemExit("BL-Client verified loading background image is missing.")
loading_background_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(loading_background_source, loading_background_target)

# Expose shape presets next to the detailed corner-radius slider and translate this editor page.
button_dialog = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/ControlButtonDialog.kt"
dialog_text = button_dialog.read_text(encoding="utf-8")
old_shape_block = """        // Joystick selalu bulat.
        if (!button.isJoystick) {
            StepSlider(
                label = "Bentuk sudut:",
                valueText = "${button.cornerRadiusDp} dp",
                value = button.cornerRadiusDp.toFloat(),
                range = 0f..ControlLimits.MAX_CORNER_DP.toFloat(),
                step = 1f,
                startLabel = "Kotak",
                endLabel = "Bulat",
                hint = "Geser ke kiri untuk sudut tajam, ke kanan untuk sudut membulat."
            ) { v -> onUpdate { it.copy(cornerRadiusDp = v.roundToInt()) } }
        } else {
            Note("Joystick selalu berbentuk bulat.")
        }"""
new_shape_block = """        if (!button.isJoystick) {
            SectionTitle("Форма кнопки:")
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                StyleChoiceChip("Квадрат", button.cornerRadiusDp == 0) {
                    onUpdate { it.copy(cornerRadiusDp = 0) }
                }
                StyleChoiceChip("Скруглённая", button.cornerRadiusDp in 1..16) {
                    onUpdate { it.copy(cornerRadiusDp = 12) }
                }
                StyleChoiceChip(
                    "Круг",
                    button.widthDp == button.heightDp && button.cornerRadiusDp >= button.widthDp / 2
                ) {
                    onUpdate {
                        val side = maxOf(it.widthDp, it.heightDp)
                        it.copy(widthDp = side, heightDp = side, cornerRadiusDp = side / 2)
                    }
                }
            }
            StepSlider(
                label = "Радиус скругления:",
                valueText = "${button.cornerRadiusDp} dp",
                value = button.cornerRadiusDp.toFloat(),
                range = 0f..ControlLimits.MAX_CORNER_DP.toFloat(),
                step = 1f,
                startLabel = "Острые углы",
                endLabel = "Круглые",
                hint = "Выбери готовую форму выше или настрой скругление вручную."
            ) { v -> onUpdate { it.copy(cornerRadiusDp = v.roundToInt()) } }
        } else {
            Note("Джойстик всегда круглый. Его цвет можно менять ниже.")
        }"""
dialog_text = bl_1_1_replace_once(dialog_text, old_shape_block, new_shape_block, "touch-button shape presets")
for (old, next) in [
    ("Kejelasan tombol:", "Прозрачность кнопки:"),
    ("Samar", "Слабо"),
    ("Hilang", "Скрыта"),
    ("Jelas", "Ярко"),
    ("Warna tombol:", "Цвет кнопки:"),
    ("Bawaan", "Стандартный"),
    ("Nuansa:", "Оттенок:"),
    ("Terang:", "Яркость:"),
    ("Ikon tombol:", "Иконка кнопки:"),
    ("Joystick selalu berbentuk bulat.", "Джойстик всегда круглый."),
    ("Pilih gambar untuk tombol ini", "Выбери понятную иконку для кнопки")
]:
    dialog_text = dialog_text.replace(old, next)
button_dialog.write_text(dialog_text, encoding="utf-8")

# Include monochrome presets (black/graphite/steel/silver/white) before color accents.
control_look = APP / "src/main/java/com/israadev/nuxlauncher/core/controls/ControlLook.kt"
control_look_text = control_look.read_text(encoding="utf-8")
neutral_palette = """    val PALETTE: List<Int> = listOf(
        0xFF080A0D, // чёрный
        0xFF252B33, // графитовый
        0xFF697380, // стальной
        0xFFB8C0CA, // серебристый
        0xFFFFFFFF, // белый
        0xFFEF5350, 0xFFFF9800, 0xFFFFD60A, 0xFF66BB6A, 0xFF26C6DA,
        0xFF42A5F5, 0xFF7E57C2, 0xFFEC407A, 0xFF795548, 0xFF9E9E9E
    ).map { it.toInt() }"""
palette_start = control_look_text.find("    val PALETTE: List<Int> = listOf(")
palette_end = control_look_text.find("\n    /**", palette_start)
if palette_start < 0 or palette_end < 0:
    raise SystemExit("BL-Client 1.1 control palette source anchors missing")
control_look_text = control_look_text[:palette_start] + neutral_palette + control_look_text[palette_end:]
control_look.write_text(control_look_text, encoding="utf-8")

# Make the joystick's selected color affect its body, edge, and thumb, not just the editor preview.
control_skin = APP / "src/main/java/com/israadev/nuxlauncher/ui/control/ControlSkin.kt"
control_text = control_skin.read_text(encoding="utf-8")
control_text = control_text.replace(
    "val baseColor = Color(0xD90D131B).copy(alpha = (0.64f + 0.25f * level) * fade)",
    "val baseTone = if (tint != 0) Color(ControlLook.normalizeColor(tint)) else Color(0xFF07090D)\n    val baseColor = baseTone.copy(alpha = (0.72f + 0.20f * level) * fade)",
    1
)
control_text = control_text.replace(
    "else -> Color(0xFFE9EDF1).copy(alpha = (0.26f + 0.16f * level) * fade)",
    "else -> if (tint != 0) Color(ControlLook.lighten(tint, 0.28f)).copy(alpha = (0.50f + 0.18f * level) * fade) else Color.White.copy(alpha = (0.30f + 0.12f * level) * fade)",
    1
)
control_text = control_text.replace(
    "Color(0xFF202833).copy(alpha = 0.96f * fade)",
    "if (tint != 0) Color(ControlLook.lighten(tint, 0.18f)).copy(alpha = 0.96f * fade) else Color(0xFF151A22).copy(alpha = 0.98f * fade)",
    1
)
control_text = control_text.replace(
    "val s = min(w, h) * (if (spec.primary) 0.52f else if (spec.system) 0.56f else 0.58f)",
    "val s = min(w, h) * (if (spec.primary) 0.60f else if (spec.system) 0.62f else 0.66f)",
    1
)
control_text = control_text.replace("val sw = s * 0.078f", "val sw = s * 0.092f", 1)
control_skin.write_text(control_text, encoding="utf-8")

# Give every touch-control icon a clearer silhouette at phone scale.
# The editor still uses the existing live drag, resize, key-binding and save logic.

# Restyle module cards and subheadings to match the black/white multi-panel reference.
menu_parts = APP / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/GameMenuParts.kt"
parts_text = menu_parts.read_text(encoding="utf-8")
parts_text = replace_kotlin_region(
    parts_text,
    "internal fun MenuSubheader(text: String) {",
    "/** Keterangan kecil",
    """internal fun MenuSubheader(text: String) {
    Text(
        text = text.uppercase(),
        color = Color.White,
        fontSize = 11.sp,
        fontWeight = FontWeight.Bold,
        letterSpacing = 0.9.sp,
        modifier = Modifier.padding(start = 6.dp, top = 4.dp, bottom = 7.dp)
    )
}""",
    "BL 1.1 module subheadings"
)
old_group = """            .clip(GroupShape)
            .background(c.container)
            .padding(horizontal = 12.dp),"""
new_group = """            .clip(GroupShape)
            .background(Color(0xE806080B))
            .border(1.dp, Color.White.copy(alpha = 0.16f), GroupShape)
            .padding(horizontal = 12.dp),"""
if old_group not in parts_text:
    raise SystemExit("BL-Client 1.1 module card anchor missing")
parts_text = parts_text.replace(old_group, new_group, 1)
menu_parts.write_text(parts_text, encoding="utf-8")

# Add fade/scale open-close animation and animated page transitions to the actual in-game menu.
game_menu = APP / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/GameMenuSheet.kt"
menu_text = game_menu.read_text(encoding="utf-8")
animation_imports = """import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.animation.togetherWith
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
"""
if "import androidx.compose.animation.AnimatedContent" not in menu_text:
    menu_text = bl_1_1_replace_once(
        menu_text,
        "import androidx.compose.foundation.background\n",
        animation_imports + "import androidx.compose.foundation.background\n",
        "game menu animation imports"
    )
page_state = """    var page by remember { mutableStateOf(MenuPage.HOME) }"""
menu_text = bl_1_1_replace_once(
    menu_text,
    page_state,
    page_state + """
    var dialogMounted by remember { mutableStateOf(visible) }
    val menuMotion by animateFloatAsState(
        targetValue = if (visible) 1f else 0f,
        animationSpec = tween(durationMillis = 230),
        label = "bl-menu-appearance"
    )
    LaunchedEffect(visible) {
        if (visible) {
            dialogMounted = true
        } else {
            delay(250L)
            dialogMounted = false
        }
    }""",
    "game menu motion state"
)
menu_text = bl_1_1_replace_once(
    menu_text,
    "    if (!visible) return\n\n    Dialog(",
    "    if (!dialogMounted) return\n\n    Dialog(",
    "game menu delayed dismissal"
)
panel_anchor = """                    .border(1.dp, AmberUi.Outline, panelShape)
                    // Menelan ketukan"""
panel_motion = """                    .border(1.dp, Color.White.copy(alpha = 0.20f), panelShape)
                    .graphicsLayer {
                        alpha = menuMotion
                        val scale = 0.965f + 0.035f * menuMotion
                        scaleX = scale
                        scaleY = scale
                    }
                    // Menelan ketukan"""
menu_text = bl_1_1_replace_once(menu_text, panel_anchor, panel_motion, "game menu fade and scale")
menu_text = menu_text.replace("val panelShape = RoundedCornerShape(topStart = 24.dp, bottomStart = 24.dp)", "val panelShape = RoundedCornerShape(16.dp)", 1)
menu_text = menu_text.replace(".background(c.surface)", ".background(Color(0xE807090C))", 1)
# The outer Dialog does not consume any callbacks; page bodies remain fully functional.
nav_body = """                    // key: changing pages resets the scroll position of the page body.
                    key(current) {
                        Column("""
animated_body = """                    AnimatedContent(
                        targetState = current,
                        modifier = Modifier.weight(1f).fillMaxHeight(),
                        transitionSpec = {
                            (fadeIn(tween(210)) + slideInHorizontally(tween(240)) { it / 14 }) togetherWith
                                (fadeOut(tween(150)) + slideOutHorizontally(tween(190)) { -it / 18 })
                        },
                        label = "bl-game-menu-page"
                    ) { animatedPage ->
                        Column("""
menu_text = bl_1_1_replace_once(menu_text, nav_body, animated_body, "game menu animated page container")
menu_text = menu_text.replace(
    """                        when (current) {""",
    """                        when (animatedPage) {""",
    1
)
page_column_old = """                        Column(
                            modifier = Modifier
                                .weight(1f)
                                .fillMaxHeight()
                                .clip(RoundedCornerShape(18.dp))"""
page_column_new = """                        Column(
                            modifier = Modifier
                                .fillMaxSize()
                                .clip(RoundedCornerShape(18.dp))"""
menu_text = bl_1_1_replace_once(menu_text, page_column_old, page_column_new, "animated menu page size")

# Increase contrast of the side rail without changing its touch callback.
menu_text = menu_text.replace(
    """.background(c.container)
            .padding(8.dp)""",
    """.background(Color(0xE806080B))
            .border(1.dp, Color.White.copy(alpha = 0.16f), RoundedCornerShape(18.dp))
            .padding(8.dp)""",
    1
)
game_menu.write_text(menu_text, encoding="utf-8")

print("BL-Client 1.1 splash, controls and animated modular menu applied.");

# ---------------------------------------------------------------------------
# BL-Client 0.8.6: responsive multi-panel in-game menu and real 4:3 stretch mode.
# ---------------------------------------------------------------------------
def bl_1_2_once(source, old, new, label):
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one anchor, found {count}")
    return source.replace(old, new, 1)

# Add a persisted display-mode toggle. Older settings JSON will use the default false value.
settings_model = APP / "src/main/java/com/israadev/nuxlauncher/core/models/LauncherSettings.kt"
settings_text = settings_model.read_text(encoding="utf-8")
settings_text = bl_1_2_once(
    settings_text,
    "    val customResHeight: Int = 0, // 240 - 4096",
    """    val customResHeight: Int = 0, // 240 - 4096
    val stretchMinecraft: Boolean = false, // 4:3 buffer stretched to fill the device screen""",
    "stretch setting persistence"
)
settings_model.write_text(settings_text, encoding="utf-8")

# Use a true 4:3 source buffer. Android scales it to the full landscape SurfaceView/TextureView.
activity = APP / "src/main/java/com/israadev/nuxlauncher/GameActivity.kt"
activity_text = activity.read_text(encoding="utf-8")
activity_text = bl_1_2_once(
    activity_text,
    """        if (settings.customResolution) return CustomResolution.gameSize(settings, screenW, screenH)
        val width = (screenW * ratio).roundToInt()
        val height = (screenH * ratio).roundToInt()
        return Pair(width, height)""",
    """        if (settings.customResolution) return CustomResolution.gameSize(settings, screenW, screenH)
        if (settings.stretchMinecraft) {
            val height = (screenH * ratio).roundToInt().coerceAtLeast(1)
            val width = (height * 4f / 3f).roundToInt().coerceAtLeast(1)
            return Pair(width, height)
        }
        val width = (screenW * ratio).roundToInt()
        val height = (screenH * ratio).roundToInt()
        return Pair(width, height)""",
    "4:3 stretch buffer calculation"
)
activity_text = bl_1_2_once(
    activity_text,
    """    private fun applyDynamicResolution(newRatio: Int) {
        val current = SettingsManager.settings.value
        val updated = current.copy(resolutionRatio = newRatio, customResolution = false)
        SettingsManager.updateSettings(this, updated)
        pushResolutionToSurface("$newRatio%")
    }""",
    """    private fun applyDynamicResolution(newRatio: Int) {
        val current = SettingsManager.settings.value
        val updated = current.copy(resolutionRatio = newRatio, customResolution = false)
        SettingsManager.updateSettings(this, updated)
        pushResolutionToSurface("$newRatio%")
    }

    /** Toggles a 4:3 game buffer stretched across the full landscape screen. */
    private fun applyMinecraftStretch(enabled: Boolean) {
        val current = SettingsManager.settings.value
        SettingsManager.updateSettings(this, current.copy(stretchMinecraft = enabled))
        pushResolutionToSurface(if (enabled) "Растяжение 4:3" else "Обычный формат")
    }""",
    "stretch toggle surface update"
)
activity_text = bl_1_2_once(
    activity_text,
    "                    onResolutionChange = { newRatio ->\n                        applyDynamicResolution(newRatio)\n                    },",
    "                    onResolutionChange = { newRatio ->\n                        applyDynamicResolution(newRatio)\n                    },\n                    onStretchMinecraftChange = { enabled -> applyMinecraftStretch(enabled) },",
    "GameActivity stretch callback"
)
activity_text = bl_1_2_once(
    activity_text,
    "    onResolutionChange: (Int) -> Unit = {},\n    onIgnoreNotchChange: () -> Unit = {},",
    "    onResolutionChange: (Int) -> Unit = {},\n    onStretchMinecraftChange: (Boolean) -> Unit = {},\n    onIgnoreNotchChange: () -> Unit = {},",
    "GameScreen stretch callback parameter"
)
activity_text = bl_1_2_once(
    activity_text,
    "            customResolutionSize = if (launcherSettings.customResolution) {",
    "            stretchMinecraft = launcherSettings.stretchMinecraft,\n            onStretchMinecraftChange = onStretchMinecraftChange,\n            customResolutionSize = if (launcherSettings.customResolution) {",
    "GameMenuSheet stretch value wiring"
)
activity.write_text(activity_text, encoding="utf-8")

# Add the callback and value to the menu's public composable signature.
game_menu = APP / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/GameMenuSheet.kt"
menu_text = game_menu.read_text(encoding="utf-8")
menu_text = bl_1_2_once(
    menu_text,
    "    customResolutionSize: Pair<Int, Int>? = null,\n    leftPanel: (@Composable BoxScope.() -> Unit)? = null",
    "    customResolutionSize: Pair<Int, Int>? = null,\n    stretchMinecraft: Boolean = false,\n    onStretchMinecraftChange: (Boolean) -> Unit = {},\n    leftPanel: (@Composable BoxScope.() -> Unit)? = null",
    "GameMenuSheet stretch parameters"
)
if "import androidx.compose.foundation.layout.FlowRow" not in menu_text:
    menu_text = bl_1_2_once(
        menu_text,
        "import androidx.compose.foundation.layout.Arrangement\n",
        "import androidx.compose.foundation.layout.Arrangement\nimport androidx.compose.foundation.layout.BoxWithConstraints\nimport androidx.compose.foundation.layout.ColumnScope\nimport androidx.compose.foundation.layout.FlowRow\n",
        "responsive menu imports"
    )

# Change the old narrow drawer to a near-full-screen responsive surface.
menu_text = menu_text.replace(".fractionWidthCapped(0.88f, 760.dp)", ".fractionWidthCapped(0.98f, 1600.dp)", 1)
menu_text = menu_text.replace(".fillMaxHeight(0.90f)", ".fillMaxHeight(0.94f)", 1)

# Replace the left rail with horizontal section tabs, leaving space for independent module panels.
old_nav = """                Row(
                    modifier = Modifier
                        .weight(1f)
                        .fillMaxWidth()
                        .padding(top = 14.dp),
                    horizontalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    MenuSideRail(
                        pages = pages,
                        selected = current,
                        onSelect = { page = it },
                        modifier = Modifier.width(128.dp).fillMaxHeight()
                    )
                    AnimatedContent("""
new_nav = """                Column(
                    modifier = Modifier
                        .weight(1f)
                        .fillMaxWidth()
                        .padding(top = 10.dp),
                    verticalArrangement = Arrangement.spacedBy(9.dp)
                ) {
                    MenuTabBar(pages = pages, selected = current, onSelect = { page = it })
                    AnimatedContent("""
menu_text = bl_1_2_once(menu_text, old_nav, new_nav, "responsive horizontal navigation")
menu_text = bl_1_2_once(
    menu_text,
    "modifier = Modifier.weight(1f).fillMaxHeight(),\n                        transitionSpec = {",
    "modifier = Modifier.weight(1f).fillMaxWidth(),\n                        transitionSpec = {",
    "responsive menu content width"
)

module_page = """                        BoxWithConstraints(modifier = Modifier.fillMaxWidth()) {
                            val columns = when {
                                maxWidth < 520.dp -> 1
                                maxWidth < 780.dp -> 2
                                maxWidth < 1120.dp -> 3
                                else -> 5
                            }
                            val gap = 10.dp
                            val moduleWidth = if (columns == 1) {
                                maxWidth
                            } else {
                                (maxWidth - gap * (columns - 1)) / columns
                            }
                            val moduleHeight = when {
                                maxWidth < 520.dp -> 218.dp
                                maxWidth < 780.dp -> 250.dp
                                maxWidth < 1120.dp -> 286.dp
                                else -> 320.dp
                            }
                            FlowRow(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.spacedBy(gap),
                                verticalArrangement = Arrangement.spacedBy(gap)
                            ) {
                                when (animatedPage) {
                                    MenuPage.HOME -> {
                                        MenuModulePanel("КЛИЕНТ", Modifier.width(moduleWidth).height(moduleHeight)) {
                                            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                                ActionTile(
                                                    modifier = Modifier.weight(1f),
                                                    icon = "keyboard",
                                                    label = "Клавиатура",
                                                    onClick = {
                                                        onDismissRequest()
                                                        onRequestKeyboard()
                                                    }
                                                )
                                                ActionTile(
                                                    modifier = Modifier.weight(1f),
                                                    icon = "eye",
                                                    label = "Кнопки",
                                                    active = isControlVisible,
                                                    slash = !isControlVisible,
                                                    onClick = onToggleControlVisibility
                                                )
                                            }
                                            Spacer(modifier = Modifier.height(6.dp))
                                            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                                ActionTile(
                                                    modifier = Modifier.weight(1f),
                                                    icon = "sliders",
                                                    label = "Настроить",
                                                    onClick = {
                                                        onDismissRequest()
                                                        onOpenCustomGui()
                                                    }
                                                )
                                                ActionTile(
                                                    modifier = Modifier.weight(1f),
                                                    icon = "terminal",
                                                    label = "Логи",
                                                    onClick = {
                                                        onDismissRequest()
                                                        onOpenConsoleLog()
                                                    }
                                                )
                                            }
                                        }
                                        MenuModulePanel("ЗАПИСЬ", Modifier.width(moduleWidth).height(moduleHeight)) {
                                            RecordBar(onClick = {
                                                onDismissRequest()
                                                onToggleRecord()
                                            })
                                            Spacer(modifier = Modifier.height(8.dp))
                                            MenuGroup {
                                                RecordModeRow(
                                                    withControls = recordWithControls,
                                                    onWithControlsChange = onRecordWithControlsChange
                                                )
                                            }
                                        }
                                        MenuModulePanel("БЫСТРЫЕ КЛАВИШИ", Modifier.width(moduleWidth).height(moduleHeight)) {
                                            KeyGrid(onSend = onSendKeycode)
                                        }
                                    }

                                    MenuPage.DISPLAY -> {
                                        MenuModulePanel("РАЗРЕШЕНИЕ", Modifier.width(moduleWidth).height(moduleHeight)) {
                                            MenuSliderRow(
                                                label = "Разрешение рендера",
                                                value = currentResolutionRatio,
                                                min = 40,
                                                max = 125,
                                                step = 5,
                                                onCommit = onResolutionChange
                                            )
                                            MenuSegmented(
                                                options = listOf("50%", "75%", "100%"),
                                                selected = if (customResolutionSize != null) -1 else when (currentResolutionRatio) {
                                                    50 -> 0
                                                    75 -> 1
                                                    100 -> 2
                                                    else -> -1
                                                },
                                                onSelect = { index -> onResolutionChange(intArrayOf(50, 75, 100)[index]) }
                                            )
                                            MenuHint(
                                                text = if (customResolutionSize != null) {
                                                    "Сейчас используется пользовательский размер."
                                                } else {
                                                    "Снизь разрешение, если FPS низкий или телефон нагревается."
                                                },
                                                modifier = Modifier.padding(top = 6.dp)
                                            )
                                        }
                                        MenuModulePanel("ЭКРАН", Modifier.width(moduleWidth).height(moduleHeight)) {
                                            MenuToggleRow(
                                                title = "FPS и RAM",
                                                subtitle = "Показывать показатели поверх игры.",
                                                checked = showFpsHud,
                                                onChange = onShowFpsHudChange
                                            )
                                            MenuDivider()
                                            MenuToggleRow(
                                                title = "Закрепить FPS",
                                                subtitle = "Показывать счётчик, даже если кнопки скрыты.",
                                                checked = fpsMode == FpsMode.PINNED,
                                                onChange = { on -> onFpsModeChange(if (on) FpsMode.PINNED else FpsMode.NORMAL) }
                                            )
                                            MenuDivider()
                                            MenuToggleRow(
                                                title = "Игнорировать вырез",
                                                subtitle = "Расширить игровую область под вырез экрана.",
                                                checked = ignoreNotch,
                                                onChange = onIgnoreNotchChange
                                            )
                                        }
                                        MenuModulePanel("РАСТЯЖЕНИЕ", Modifier.width(moduleWidth).height(moduleHeight)) {
                                            if (customResolutionSize != null) {
                                                MenuHint(
                                                    text = "Сейчас включено пользовательское разрешение. Растяжение настраивается его шириной и высотой.",
                                                    modifier = Modifier.padding(vertical = 8.dp)
                                                )
                                            } else {
                                                MenuToggleRow(
                                                    title = "Растянуть Minecraft",
                                                    subtitle = "Рендер 4:3 растягивается на весь экран. Выключи, чтобы вернуть обычные пропорции.",
                                                    checked = stretchMinecraft,
                                                    onChange = onStretchMinecraftChange
                                                )
                                            }
                                        }
                                    }

                                    MenuPage.CONTROLS -> {
                                        MenuModulePanel("КАМЕРА И КУРСОР", Modifier.width(moduleWidth).height(moduleHeight)) {
                                            MenuSliderRow(
                                                label = "Чувствительность камеры",
                                                value = captureSensitivity,
                                                min = 25,
                                                max = 250,
                                                step = 5,
                                                onCommit = onCaptureSensitivityChange
                                            )
                                            MenuDivider()
                                            MenuSliderRow(
                                                label = "Скорость курсора",
                                                value = cursorSensitivity,
                                                min = 25,
                                                max = 250,
                                                step = 5,
                                                onCommit = onCursorSensitivityChange
                                            )
                                            settings?.let { s ->
                                                MenuDivider()
                                                MenuSliderRow(
                                                    label = "Размер курсора",
                                                    value = s.mouseSizeDp.coerceIn(16, 48),
                                                    min = 16,
                                                    max = 48,
                                                    step = 2,
                                                    suffix = "dp",
                                                    onCommit = { v -> onUpdateSettings { it.copy(mouseSizeDp = v) } }
                                                )
                                            }
                                            MenuDivider()
                                            MenuChoiceRow(
                                                title = "Режим касания",
                                                options = listOf("Свайп", "Нажатие"),
                                                selected = if (mouseControlMode == MouseControlMode.SLIDE) 0 else 1,
                                                onSelect = { index ->
                                                    onMouseControlModeChange(
                                                        if (index == 0) MouseControlMode.SLIDE else MouseControlMode.CLICK
                                                    )
                                                }
                                            )
                                        }
                                        MenuModulePanel("ЖЕСТЫ КНОПОК", Modifier.width(moduleWidth).height(moduleHeight)) {
                                            MenuToggleRow(
                                                title = "Поворот камеры кнопками",
                                                subtitle = "Удерживай кнопку атаки или прыжка и веди палец.",
                                                checked = buttonLookDrag,
                                                onChange = onButtonLookDragChange
                                            )
                                            MenuDivider()
                                            MenuToggleRow(
                                                title = "Переход между кнопками",
                                                subtitle = "Проводить пальцем между кнопками без отрыва.",
                                                checked = buttonSlide,
                                                onChange = onButtonSlideChange
                                            )
                                        }
                                        if (showScreenControls) {
                                            MenuModulePanel("ЭКРАННЫЕ КНОПКИ", Modifier.width(moduleWidth).height(moduleHeight)) {
                                                MenuSliderRow(
                                                    label = "Прозрачность",
                                                    value = controlOpacityPercent.coerceIn(30, 100),
                                                    min = 30,
                                                    max = 100,
                                                    step = 5,
                                                    onCommit = onControlOpacityChange
                                                )
                                                MenuDivider()
                                                MenuToggleRow(
                                                    title = "Атака касанием",
                                                    subtitle = "Нажатие по свободной области запускает атаку.",
                                                    checked = touchAttack,
                                                    onChange = onTouchAttackChange
                                                )
                                                MenuDivider()
                                                MenuToggleRow(
                                                    title = "Слоты касанием",
                                                    subtitle = "Выбор слота на панели быстрого доступа.",
                                                    checked = hotbarTouch,
                                                    onChange = onHotbarTouchChange
                                                )
                                                settings?.let { s ->
                                                    MenuDivider()
                                                    MenuToggleRow(
                                                        title = "Предпросмотр ввода",
                                                        subtitle = "Показывать набираемый текст над клавиатурой.",
                                                        checked = s.typingPreview,
                                                        onChange = { on -> onUpdateSettings { it.copy(typingPreview = on) } }
                                                    )
                                                }
                                            }
                                        }
                                        settings?.let { s ->
                                            MenuModulePanel("ФИЗИЧЕСКАЯ МЫШЬ", Modifier.width(moduleWidth).height(moduleHeight)) {
                                                MenuSliderRow(
                                                    label = "Скорость курсора мыши",
                                                    value = s.physicalMouseCursorSpeed.coerceIn(20, 300),
                                                    min = 20,
                                                    max = 300,
                                                    step = 10,
                                                    onCommit = { v -> onUpdateSettings { it.copy(physicalMouseCursorSpeed = v) } }
                                                )
                                                MenuDivider()
                                                MenuSliderRow(
                                                    label = "Скорость камеры мышью",
                                                    value = s.physicalMouseCameraSpeed.coerceIn(20, 300),
                                                    min = 20,
                                                    max = 300,
                                                    step = 10,
                                                    onCommit = { v -> onUpdateSettings { it.copy(physicalMouseCameraSpeed = v) } }
                                                )
                                                MenuHint(
                                                    text = "Действует для подключённой мыши.",
                                                    modifier = Modifier.padding(top = 6.dp)
                                                )
                                            }
                                        }
                                    }

                                    MenuPage.GYRO -> {
                                        MenuModulePanel("ГИРОСКОП", Modifier.width(moduleWidth).height(moduleHeight)) {
                                            if (!gyroSupported) {
                                                MenuHint(
                                                    text = "На устройстве нет гироскопа, поэтому функция недоступна.",
                                                    modifier = Modifier.padding(vertical = 12.dp)
                                                )
                                            } else {
                                                MenuToggleRow(
                                                    title = "Камера с гироскопом",
                                                    subtitle = "Поворачивать камеру движением телефона.",
                                                    checked = gyroEnabled,
                                                    onChange = onGyroEnabledChange
                                                )
                                                if (gyroEnabled) {
                                                    MenuDivider()
                                                    MenuSliderRow(
                                                        label = "Чувствительность",
                                                        value = gyroSensitivity.coerceIn(25, 400),
                                                        min = 25,
                                                        max = 400,
                                                        step = 5,
                                                        onCommit = onGyroSensitivityChange
                                                    )
                                                    MenuDivider()
                                                    MenuSliderRow(
                                                        label = "Сглаживание",
                                                        value = gyroSmoothing.coerceIn(0, 100),
                                                        min = 0,
                                                        max = 100,
                                                        step = 5,
                                                        onCommit = onGyroSmoothingChange
                                                    )
                                                    if (gyroSoftware) {
                                                        MenuHint(
                                                            text = "Программный гироскоп может немного запаздывать. Сглаживание уменьшает дрожание.",
                                                            modifier = Modifier.padding(vertical = 6.dp)
                                                        )
                                                    }
                                                    MenuDivider()
                                                    MenuToggleRow(
                                                        title = "Инвертировать вертикаль",
                                                        subtitle = "Изменить направление вертикального наклона.",
                                                        checked = gyroInvertY,
                                                        onChange = onGyroInvertYChange
                                                    )
                                                }
                                            }
                                        }
                                    }

                                    MenuPage.RECORD -> {
                                        MenuModulePanel("ЗАПИСЬ ЭКРАНА", Modifier.width(moduleWidth).height(moduleHeight)) {
                                            RecordBar(onClick = {
                                                onDismissRequest()
                                                onToggleRecord()
                                            })
                                            MenuDivider()
                                            RecordModeRow(
                                                withControls = recordWithControls,
                                                onWithControlsChange = onRecordWithControlsChange
                                            )
                                        }
                                        settings?.let { s ->
                                            MenuModulePanel("КАЧЕСТВО ЗАПИСИ", Modifier.width(moduleWidth).height(moduleHeight)) {
                                                MenuChoiceRow(
                                                    title = "Качество видео",
                                                    options = listOf("Эконом", "Среднее", "Высокое"),
                                                    selected = when (s.recordQuality) {
                                                        "eco" -> 0
                                                        "high" -> 2
                                                        else -> 1
                                                    },
                                                    onSelect = { index ->
                                                        val quality = arrayOf("eco", "light", "high")[index]
                                                        onUpdateSettings { it.copy(recordQuality = quality) }
                                                    },
                                                    hint = "540p / 720p / 1080p"
                                                )
                                                MenuDivider()
                                                MenuChoiceRow(
                                                    title = "FPS записи",
                                                    options = listOf("30 FPS", "60 FPS"),
                                                    selected = if (s.recordFps >= 60) 1 else 0,
                                                    onSelect = { index ->
                                                        val rate = if (index == 1) 60 else 30
                                                        onUpdateSettings { it.copy(recordFps = rate) }
                                                    }
                                                )
                                            }
                                        }
                                    }
                                }
                            }
                        }"""
menu_text = replace_kotlin_region(
    menu_text,
    "                        when (animatedPage) {",
    """                        Spacer(modifier = Modifier.height(8.dp))
                    }
                }""",
    module_page,
    "responsive menu page modules"
)

# Let the module cards, not one opaque parent sheet, define the visual structure.
menu_text = bl_1_2_once(
    menu_text,
    """.clip(RoundedCornerShape(18.dp))
                                .background(c.container)
                                .padding(horizontal = 14.dp, vertical = 12.dp)""",
    """.padding(horizontal = 2.dp, vertical = 4.dp)""",
    "remove opaque page sheet behind modules"
)

module_anchor = """@Composable
private fun RightPanelHandle(onShow: () -> Unit) {"""
module_helper = """@Composable
private fun MenuModulePanel(
    title: String,
    modifier: Modifier = Modifier,
    content: @Composable ColumnScope.() -> Unit
) {
    val shape = RoundedCornerShape(13.dp)
    Column(
        modifier = modifier
            .clip(shape)
            .background(Color(0xE90A0C10))
            .border(1.dp, Color.White.copy(alpha = 0.22f), shape)
            .padding(horizontal = 10.dp, vertical = 9.dp)
    ) {
        Text(
            text = title,
            color = Color.White,
            fontSize = 10.5.sp,
            fontWeight = FontWeight.Bold,
            letterSpacing = 1.0.sp,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis
        )
        Spacer(modifier = Modifier.height(7.dp))
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(1.dp)
                .background(Color.White.copy(alpha = 0.18f))
        )
        Spacer(modifier = Modifier.height(5.dp))
        Column(
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth()
                .verticalScroll(rememberScrollState()),
            content = content
        )
    }
}

"""
menu_text = bl_1_2_once(menu_text, module_anchor, module_helper + module_anchor, "menu module card helper")
# Keep the full overlay transparent so Minecraft remains visible between the separate cards.
menu_text = menu_text.replace(
    ".background(Color(0xE807090C))",
    ".background(Color(0x33070A0E))",
    1
)
menu_text = menu_text.replace(
    ".border(1.dp, Color.White.copy(alpha = 0.20f), panelShape)",
    ".border(1.dp, Color.Transparent, panelShape)",
    1
)
game_menu.write_text(menu_text, encoding="utf-8")

# Keep the module surface itself black; MenuGroup is an unboxed content container inside a module.
menu_parts = APP / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/GameMenuParts.kt"
parts_text = menu_parts.read_text(encoding="utf-8")
parts_text = replace_kotlin_region(
    parts_text,
    "internal fun MenuGroup(content: @Composable ColumnScope.() -> Unit) {",
    "/** Garis halus",
    """internal fun MenuGroup(content: @Composable ColumnScope.() -> Unit) {
    Column(
        modifier = Modifier.fillMaxWidth().padding(horizontal = 2.dp),
        content = content
    )
}""",
    "flat menu group inside modules"
)
menu_parts.write_text(parts_text, encoding="utf-8")

print("BL-Client 0.8.6 responsive multi-panel menu and 4:3 stretch mode applied.")


