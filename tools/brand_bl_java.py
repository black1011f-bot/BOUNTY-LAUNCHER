#!/usr/bin/env python3
"""Apply BL-Client Android branding to the pinned Java launcher source tree."""
from pathlib import Path
import shutil
import re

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
replace(gradle, 'versionCode = System.getenv("GITHUB_RUN_NUMBER")?.toIntOrNull()?.let { 100 + it } ?: 10',
        'versionCode = System.getenv("GITHUB_RUN_NUMBER")?.toIntOrNull()?.let { 100 + it } ?: 1',
        "versionCode")
version_file = ROOT / "BL_CLIENT_VERSION"
version_name = version_file.read_text(encoding="utf-8").strip()
if not re.fullmatch(r"\\d+\\.\\d+\\.\\d+", version_name):
    raise SystemExit(f"Invalid BL_CLIENT_VERSION: {version_name!r}")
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

# Use the exact Bounty Gaming icon already supplied in the repository.
source_icon = ROOT / "BOUNTY-LAUNCHER-MOBILE/app/src/main/res/drawable-nodpi/bounty_launcher_user.webp"
if not source_icon.is_file():
    raise SystemExit("The supplied Bounty Launcher icon is missing.")
drawable = APP / "src/main/res/drawable-nodpi"
drawable.mkdir(parents=True, exist_ok=True)
shutil.copy2(source_icon, drawable / "bl_client_icon.webp")

# Adaptive launcher icon uses the supplied artwork, with a neutral dark background.
res = APP / "src/main/res"
(res / "values").mkdir(parents=True, exist_ok=True)
color_xml = res / "values/bl_client_colors.xml"
color_xml.write_text('<resources><color name="bl_client_icon_background">#08090B</color></resources>\n', encoding="utf-8")
adaptive_dir = res / "mipmap-anydpi-v26"
adaptive_dir.mkdir(parents=True, exist_ok=True)
adaptive = '''<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/bl_client_icon_background" />
    <foreground android:drawable="@drawable/bl_client_icon_foreground" />
</adaptive-icon>
'''
for name in ("ic_launcher.xml", "ic_launcher_round.xml"):
    (adaptive_dir / name).write_text(adaptive, encoding="utf-8")
foreground = res / "drawable/bl_client_icon_foreground.xml"
foreground.parent.mkdir(parents=True, exist_ok=True)
foreground.write_text('''<bitmap xmlns:android="http://schemas.android.com/apk/res/android"
    android:src="@drawable/bl_client_icon"
    android:gravity="center"
    android:antialias="true" />
''', encoding="utf-8")

# Keep the original open-source license and third-party notices intact.
print("BL-Client branding applied.")
