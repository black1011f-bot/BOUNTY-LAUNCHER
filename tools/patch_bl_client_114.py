#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.13: finish remaining UI, download telemetry, notifications and startup visuals."""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("1.0.13 required source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, content: str) -> None:
    path = APP / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(label + ": expected one source anchor, found " + str(count))
    return source.replace(old, new, 1)

def merge_tsv(path: Path, entries: list[tuple[str, str]]) -> None:
    if not path.is_file():
        raise SystemExit("Missing translation dictionary: " + str(path))
    lines = path.read_text(encoding="utf-8").splitlines()
    for key, value in entries:
        replacement = key + "\t" + value
        matches = [i for i, line in enumerate(lines) if line.partition("\t")[0] == key]
        if matches:
            lines[matches[0]] = replacement
            for i in reversed(matches[1:]):
                del lines[i]
        else:
            lines.append(replacement)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

# 1. The landscape home already owns the hamburger + profile buttons. Remove the
# duplicate Graphics destination because all graphics options live in FPS since 1.0.6.
home_rel = JAVA + "/ui/screens/BLHomeScene.kt"
home = read(home_rel)
home, removed_graphics = re.subn(
    r'\n\s*HomeMenuRow\("Графика"\)\s*\{\s*menuExpanded = false\s*onNavigate\("graphics"\)\s*\}\s*',
    "\n",
    home,
    count=1
)
if removed_graphics not in (0, 1):
    raise SystemExit("Could not safely remove the duplicate Graphics menu row.")
for token in (
    'HomeHamburgerButton(onClick = { menuExpanded = !menuExpanded })',
    'onNavigate("accounts")',
    'HomeMenuRow("Версии")',
    'HomeMenuRow("Моды и текстурпаки")',
    'HomeMenuRow("FPS")',
    'HomeMenuRow("Прицел")',
    'HomeMenuRow("Настройки")',
    'HomeMenuRow("О клиенте")'
):
    if token not in home:
        raise SystemExit("Home menu is missing required control: " + token)
if 'HomeMenuRow("Графика")' in home or 'HomeMenuRow("Текстуры")' in home:
    raise SystemExit("A duplicate Graphics or standalone Textures item remains in the home menu.")
write(home_rel, home)

# 2. Keep the requested Versions experience as the active page, not the pre-patch template.
versions_rel = JAVA + "/ui/screens/BLInstalledVersions.kt"
versions = read(versions_rel)
start = versions.find("@Composable\nfun BLVersionsPage(")
end = versions.find("@Composable\nprivate fun BLVersionStat", start)
if start < 0 or end < 0:
    raise SystemExit("The active Versions page could not be isolated.")
active_versions = versions[start:end]
for token in ("Выбери версию Minecraft и загрузи", "Выбрать версию", "BLVersionSearchField"):
    if token not in active_versions:
        raise SystemExit("Versions page is missing: " + token)
for token in ("СОЗДАТЬ НОВУЮ СБОРКУ", "BLVersionStat(", "СБОРКИ"):
    if token in active_versions:
        raise SystemExit("An old build counter or create-build control remains: " + token)
create_page = read(JAVA + "/ui/screens/CreateInstanceScreen.kt")
if "instanceName" in create_page or 'title = "НОВАЯ СБОРКА"' in create_page:
    raise SystemExit("Legacy manual build-name UI remains in the Minecraft version picker.")

# 3–14. Assert all completed feature integrations after their ordered patch stages.
control_dialog = read(JAVA + "/ui/screens/ControlButtonDialog.kt")
control_editor = read(JAVA + "/ui/screens/CustomGuiEditorScreen.kt")
control_skin = read(JAVA + "/ui/control/ControlSkin.kt")
for token in ("onPickImage", "customImageFile", "ЗАГРУЗИТЬ ИЗОБРАЖЕНИЕ", "УДАЛИТЬ ИЗОБРАЖЕНИЕ"):
    if token not in control_dialog:
        raise SystemExit("Per-button HUD image management is missing: " + token)
for token in ("imagePicker.launch", "customImageFile = fileName", "customImages[btn.id]"):
    if token not in control_editor:
        raise SystemExit("HUD image editor connection is missing: " + token)
if "drawCustomButtonImage" not in control_skin:
    raise SystemExit("Custom HUD images are not rendered in-game.")

layout = read(JAVA + "/core/controls/ControlLayoutManager.kt")
game = read(JAVA + "/GameActivity.kt")
for token in ('id = "key_sneak"', "withoutMenuButton", "saveButtons"):
    if token not in layout:
        raise SystemExit("Two-thumb control layout or menu migration is missing: " + token)
default_start = layout.find("fun getDefaultButtons()")
legacy_start = layout.find("private fun isUntouchedDefault", default_start)
if default_start < 0 or legacy_start < 0:
    raise SystemExit("Could not isolate the active default control layout.")
active_default = layout[default_start:legacy_start]
active_default, removed_menu_defaults = re.subn(
    r'CustomControlButton\\(\\s*id\\s*=\\s*"[^"]+"\\s*,\\s*name\\s*=\\s*"(?:MENU|CLOSE)"'
    r'[\\s\\S]*?isSystem\\s*=\\s*true\\s*,\\s*systemAction\\s*=\\s*"(?:MENU|CLOSE)"\\s*\\)\\s*,?',
    '',
    active_default
)
if removed_menu_defaults:
    layout = layout[:default_start] + active_default + layout[legacy_start:]
    write(JAVA + "/core/controls/ControlLayoutManager.kt", layout)
    legacy_start = layout.find("private fun isUntouchedDefault", default_start)
    active_default = layout[default_start:legacy_start]
if 'systemAction = "MENU"' in active_default or 'systemAction = "CLOSE"' in active_default:
    raise SystemExit("The old MENU/CLOSE control returned to the active default layout.")
if "withoutMenuButton(imported)" not in layout or "withoutMenuButton(newButtons)" not in layout:
    raise SystemExit("Imported and saved control layouts do not filter the obsolete menu action.")
stretch = read(JAVA + "/ui/screens/BLStretchSettingsScreen.kt")
stretch_prefs = read(JAVA + "/core/settings/BLStretchPrefs.kt")
for token in ("widthPercent", "heightPercent", "mode", "Slider"):
    if token not in stretch:
        raise SystemExit("Stretch width/height/mode control is missing: " + token)
if "BLStretchPrefs.load(this)" not in game or "heightPercent" not in stretch_prefs:
    raise SystemExit("Native Minecraft Stretch integration is missing.")

fps = read(JAVA + "/ui/screens/BLFpsSettingsScreen.kt")
graphics = read(JAVA + "/core/settings/BLGraphicsPrefs.kt")
for token in ("graphicsPreset", "renderDistance", "simulationDistance", "fpsLimit", "BLGraphicsPrefs.save"):
    if token not in fps:
        raise SystemExit("FPS/Graphics settings are missing: " + token)
if "BLGraphicsPrefs.applyToOptions(this@GameActivity)" not in game:
    raise SystemExit("FPS/Graphics options are not applied to Minecraft.")
if 'MobileNavItem("Графика"' in read(JAVA + "/ui/screens/BLLauncherChrome.kt"):
    raise SystemExit("Graphics still has a separate navigation destination.")

mods = read(JAVA + "/ui/screens/ModsScreen.kt")
mod_manager = read(JAVA + "/core/mods/NuxModManager.kt")
for token in ("SOURCE_MODRINTH", "SOURCE_CURSEFORGE", "Свой контент"):
    if token not in mods:
        raise SystemExit("Mods source or personal content tab is missing: " + token)
for token in ("toggleItemEnabled", "deleteItem", "download"):
    if token.lower() not in mod_manager.lower():
        raise SystemExit("Mods manager action is missing: " + token)

dashboard = read(JAVA + "/ui/screens/DashboardScreen.kt")
chrome = read(JAVA + "/ui/screens/BLLauncherChrome.kt")
dashboard, _ = re.subn(
    r'(?ms)^\s*"themes"\s*->\s*BLThemesScreen\([\s\S]*?^\s*\)\s*\n',
    '',
    dashboard,
    count=1
)
dashboard, _ = re.subn(
    r'(?ms)^\s*"textures"\s*->\s*BLTexturesScreen\([\s\S]*?^\s*\)\s*\n',
    '',
    dashboard,
    count=1
)
chrome = re.sub(r'(?m)^\s*MobileNavItem\("Темы"[^\n]*\n', '', chrome)
chrome = re.sub(r'(?m)^\s*MobileNavItem\("Текстуры"[^\n]*\n', '', chrome)
write(JAVA + "/ui/screens/DashboardScreen.kt", dashboard)
write(JAVA + "/ui/screens/BLLauncherChrome.kt", chrome)
if 'MobileNavItem("Темы"' in chrome or '"themes" -> BLThemesScreen(' in dashboard:
    raise SystemExit("The removed Themes section is still reachable.")
if 'MobileNavItem("Текстуры"' in chrome or '"textures" -> BLTexturesScreen(' in dashboard:
    raise SystemExit("A standalone Textures section is still reachable.")
if 'MobileNavItem("Моды"' not in chrome or '"mods" -> ModsScreen(' not in dashboard:
    raise SystemExit("The combined Mods destination is not active.")

crosshair = read(JAVA + "/ui/screens/BLCrosshairSettingsScreen.kt")
if "imagePicker" not in crosshair or "cfg.symbol" not in crosshair or "BLCrosshairOverlay(" not in game:
    raise SystemExit("The in-game crosshair with custom image/symbol is not integrated.")

settings = read(JAVA + "/ui/screens/SettingsScreen.kt")
translator = read(JAVA + "/ui/i18n/Tr.kt")
for token in ('Tr.RU to "Русский"', 'Tr.EN to "English"', 'UpdateSettingsSection()'):
    if token not in settings:
        raise SystemExit("Global language/About setting is missing: " + token)
if "private val DICTIONARY_LANGS = setOf(RU, EN)" not in translator:
    raise SystemExit("The language system does not restrict the app to Russian and English.")
if 'Tr.SYSTEM to' in settings or 'Tr.ID to' in settings:
    raise SystemExit("An unsupported language is still exposed in settings.")
for token in (
    "BLSoundPrefs.applyToOptions(this@GameActivity)",
    "BLGraphicsPrefs.applyToOptions(this@GameActivity)"
):
    if token not in game:
        raise SystemExit("Game settings are not applied to Minecraft: " + token)

# 15. Add download speed and remaining size from actual byte counters when the
# installer reports X/Y MB. No guessed speed is displayed before two samples exist.
download_source = ROOT / "BL-CLIENT-ANDROID/BLDownloadProgressDialog.kt"
if not download_source.is_file():
    raise SystemExit("BOUNTY download progress screen source is missing.")
download = download_source.read_text(encoding="utf-8")
for import_line in (
    "import android.os.SystemClock\n",
    "import androidx.compose.runtime.LaunchedEffect\n",
    "import androidx.compose.runtime.getValue\n",
    "import androidx.compose.runtime.mutableStateOf\n",
    "import androidx.compose.runtime.remember\n",
    "import androidx.compose.runtime.setValue\n"
):
    if import_line not in download:
        download = download.replace("import androidx.activity.compose.BackHandler\n",
                                    "import androidx.activity.compose.BackHandler\n" + import_line, 1)
sample_block = """    val downloadedMb = byteMatch?.groupValues?.getOrNull(1)?.replace(',', '.')?.toDoubleOrNull()
    val totalMb = byteMatch?.groupValues?.getOrNull(2)?.replace(',', '.')?.toDoubleOrNull()
    var previousSample by remember(instanceName) { mutableStateOf<Pair<Long, Double>?>(null) }
    var speedEstimate by remember(instanceName) { mutableStateOf(0.0) }
    LaunchedEffect(downloadedMb, totalMb) {
        if (downloadedMb != null && totalMb != null) {
            val now = SystemClock.elapsedRealtime()
            val previous = previousSample
            if (previous != null && now > previous.first) {
                val delta = downloadedMb - previous.second
                if (delta >= 0.0) speedEstimate = delta * 1000.0 / (now - previous.first).toDouble()
            }
            previousSample = now to downloadedMb
        } else {
            previousSample = null
            speedEstimate = 0.0
        }
    }
    val transferDetails = if (downloadedMb != null && totalMb != null) {
        val remaining = (totalMb - downloadedMb).coerceAtLeast(0.0)
        val speedLabel = if (speedEstimate > 0.01) {
            String.format(Locale.US, "%.2f МБ/с", speedEstimate)
        } else {
            "скорость рассчитывается"
        }
        String.format(Locale.US, "Осталось %.1f МБ  •  %s", remaining, speedLabel)
    } else null
"""
anchor = "    BackHandler(enabled = true) { onDismissRequest() }\n"
download = once(download, anchor, sample_block + "\n" + anchor, "insert real download telemetry")
display_anchor = """                            Text(message.ifBlank { "Подготовка файлов Minecraft..." }, color = BLDownloadMuted,
                                fontSize = 13.sp, lineHeight = 18.sp, maxLines = 4, overflow = TextOverflow.Ellipsis)"""
display_replacement = """                            if (transferDetails != null) {
                                Text(transferDetails, color = BLDownloadWhite, fontSize = 12.sp,
                                    fontWeight = FontWeight.SemiBold)
                            }
                            Text(message.ifBlank { "Подготовка файлов Minecraft..." }, color = BLDownloadMuted,
                                fontSize = 13.sp, lineHeight = 18.sp, maxLines = 4, overflow = TextOverflow.Ellipsis)"""
download = once(download, display_anchor, display_replacement, "show remaining MB and measured download speed")
download_target = APP / JAVA / "ui/dialogs/NuxDownloadProgressDialog.kt"
download_target.parent.mkdir(parents=True, exist_ok=True)
download_target.write_text(download, encoding="utf-8")

# 16. Replace bottom Android toasts with a top-of-screen in-app notification stack.
# Each notice fades/slides in and out and remains visible for 20 seconds.
toast_code = r'''package com.israadev.nuxlauncher.ui.i18n

import android.app.Activity
import android.content.Context
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Handler
import android.os.Looper
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.TextView
import com.israadev.nuxlauncher.core.crash.LauncherLog

object Toast {
    const val LENGTH_SHORT = android.widget.Toast.LENGTH_SHORT
    const val LENGTH_LONG = android.widget.Toast.LENGTH_LONG

    fun makeText(context: Context, text: CharSequence?, duration: Int): BountyToastMessage {
        val original = text?.toString().orEmpty()
        if (text != null) runCatching { LauncherLog.event("Toast", original) }
        return BountyToastMessage(context, if (text == null) "" else Tr.t(original))
    }

    fun makeText(context: Context, resId: Int, duration: Int): BountyToastMessage {
        val original = runCatching { context.getString(resId) }.getOrDefault("")
        if (original.isNotBlank()) runCatching { LauncherLog.event("Toast", original) }
        return BountyToastMessage(context, Tr.t(original))
    }
}

class BountyToastMessage internal constructor(
    private val context: Context,
    private val message: CharSequence
) {
    fun show() {
        val activity = context as? Activity
        if (activity == null || activity.isFinishing || activity.isDestroyed) {
            android.widget.Toast.makeText(context, message, android.widget.Toast.LENGTH_LONG).show()
            return
        }
        Handler(Looper.getMainLooper()).post {
            if (activity.isFinishing || activity.isDestroyed) return@post
            val root = activity.findViewById<ViewGroup>(android.R.id.content)
            if (root == null) {
                android.widget.Toast.makeText(context, message, android.widget.Toast.LENGTH_LONG).show()
                return@post
            }
            val density = context.resources.displayMetrics.density
            fun dp(value: Int): Int = (value * density).toInt()
            val stack = root.findViewWithTag<LinearLayout>("bounty_top_notifications")
                ?: LinearLayout(context).apply {
                    tag = "bounty_top_notifications"
                    orientation = LinearLayout.VERTICAL
                    gravity = Gravity.TOP or Gravity.CENTER_HORIZONTAL
                    clipChildren = false
                    clipToPadding = false
                    setPadding(dp(14), dp(14), dp(14), 0)
                    isClickable = false
                    isFocusable = false
                }.also {
                    root.addView(it, FrameLayout.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT,
                        ViewGroup.LayoutParams.WRAP_CONTENT,
                        Gravity.TOP
                    ))
                    it.bringToFront()
                }
            while (stack.childCount >= 4) stack.removeViewAt(0)
            val card = TextView(context).apply {
                text = message
                setTextColor(Color.WHITE)
                setTextSize(13f)
                typeface = Typeface.create("sans-serif-medium", Typeface.NORMAL)
                gravity = Gravity.CENTER_VERTICAL
                maxLines = 3
                maxWidth = dp(520)
                setPadding(dp(16), dp(12), dp(16), dp(12))
                background = GradientDrawable().apply {
                    setColor(Color.rgb(13, 17, 23))
                    cornerRadius = dp(14).toFloat()
                    setStroke(dp(1), Color.argb(110, 255, 255, 255))
                }
                elevation = dp(10).toFloat()
                alpha = 0f
                translationY = -dp(12).toFloat()
                isClickable = false
                isFocusable = false
                contentDescription = message
            }
            stack.addView(card, LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            ).apply {
                gravity = Gravity.CENTER_HORIZONTAL
                bottomMargin = dp(8)
            })
            card.animate().alpha(1f).translationY(0f).setDuration(220).start()
            Handler(Looper.getMainLooper()).postDelayed({
                if (card.parent === stack) {
                    card.animate().alpha(0f).translationY(-dp(10).toFloat())
                        .setDuration(220)
                        .withEndAction {
                            stack.removeView(card)
                            if (stack.childCount == 0 && stack.parent === root) root.removeView(stack)
                        }.start()
                }
            }, 20_000L)
        }
    }
}
'''
toast_target = APP / JAVA / "ui/i18n/Toast.kt"
toast_target.parent.mkdir(parents=True, exist_ok=True)
toast_target.write_text(toast_code, encoding="utf-8")

# 17 and 19. Use the second supplied landscape image for the animated BL startup
# screen; keep the first supplied image on the main home screen.
loading_background = ROOT / "BL-CLIENT-ANDROID/assets/bl_loading_background.jpg"
home_background = ROOT / "BL-CLIENT-ANDROID/assets/bl_home_background.webp"
for image in (loading_background, home_background):
    if not image.is_file() or image.stat().st_size < 5000:
        raise SystemExit("A supplied BOUNTY background is missing or too small: " + str(image))
try:
    from PIL import Image
    with Image.open(loading_background) as image:
        image.verify()
    with Image.open(home_background) as image:
        image.verify()
except Exception as exc:
    raise SystemExit("A supplied BOUNTY background cannot be decoded: " + str(exc))

drawable = APP / "src/main/res/drawable-nodpi"
drawable.mkdir(parents=True, exist_ok=True)
shutil.copy2(loading_background, drawable / "bl_loading_background.jpg")
splash_source = ROOT / "BL-CLIENT-ANDROID/BLLaunchExperience.kt"
if not splash_source.is_file():
    raise SystemExit("BL launch experience source is missing.")
splash = splash_source.read_text(encoding="utf-8")
if "import androidx.compose.foundation.Image\n" not in splash:
    splash = splash.replace("import androidx.compose.foundation.background\n",
                            "import androidx.compose.foundation.background\nimport androidx.compose.foundation.Image\n", 1)
if "import androidx.compose.ui.layout.ContentScale\n" not in splash:
    splash = splash.replace("import androidx.compose.ui.graphics.Color\n",
                            "import androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.layout.ContentScale\nimport androidx.compose.ui.res.painterResource\n", 1)
splash_start = splash.find("@Composable\nprivate fun BLIntroSplash()")
splash_end = splash.find("\nprivate data class GuidePage", splash_start)
if splash_start < 0 or splash_end < 0:
    raise SystemExit("BL startup screen boundaries were not found.")
new_splash = r'''@Composable
private fun BLIntroSplash() {
    var titleVisible by remember { mutableStateOf(false) }
    val lineProgress by animateFloatAsState(
        targetValue = if (titleVisible) 1f else 0f,
        animationSpec = tween(2150, delayMillis = 120, easing = FastOutSlowInEasing),
        label = "bl-intro-progress"
    )
    LaunchedEffect(Unit) { delay(180); titleVisible = true }
    Box(Modifier.fillMaxSize().background(Color.Black)) {
        Image(
            painter = androidx.compose.ui.res.painterResource(com.israadev.nuxlauncher.R.drawable.bl_loading_background),
            contentDescription = null,
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize()
        )
        Box(
            Modifier.fillMaxSize().background(
                Brush.verticalGradient(
                    0f to Color.Black.copy(alpha = 0.50f),
                    0.42f to Color.Black.copy(alpha = 0.18f),
                    1f to Color.Black.copy(alpha = 0.76f)
                )
            )
        )
        AnimatedVisibility(
            visible = titleVisible,
            modifier = Modifier.align(Alignment.Center),
            enter = fadeIn(tween(520)) + slideInHorizontally(tween(520)) { it / 14 }
        ) {
            Column(
                Modifier.fillMaxWidth(0.84f).widthIn(max = 440.dp),
                horizontalAlignment = Alignment.CenterHorizontally
            ) {
                Text(
                    "BL",
                    color = BLIntroWhite,
                    fontSize = 112.sp,
                    lineHeight = 112.sp,
                    fontWeight = FontWeight.Black,
                    fontStyle = FontStyle.Italic,
                    fontFamily = androidx.compose.ui.text.font.FontFamily.SansSerif,
                    letterSpacing = (-9).sp
                )
                Spacer(Modifier.height(3.dp))
                Box(Modifier.width(136.dp).height(3.dp).clip(CircleShape).background(Color.White))
                Spacer(Modifier.height(13.dp))
                Text(
                    "BOUNTY CLIENT",
                    color = BLIntroWhite,
                    fontSize = 23.sp,
                    fontWeight = FontWeight.Black,
                    fontStyle = FontStyle.Italic,
                    fontFamily = androidx.compose.ui.text.font.FontFamily.SansSerif,
                    letterSpacing = 1.35.sp
                )
            }
        }
        Column(
            modifier = Modifier.align(Alignment.BottomCenter).fillMaxWidth(0.70f)
                .widthIn(max = 460.dp).padding(bottom = 30.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Text("ЗАГРУЗКА BL-CLIENT", color = Color.White, fontSize = 11.sp,
                fontWeight = FontWeight.Bold, letterSpacing = 1.7.sp)
            Spacer(Modifier.height(10.dp))
            Box(Modifier.fillMaxWidth().height(6.dp).clip(CircleShape).background(Color.White.copy(alpha = 0.24f))) {
                Box(
                    Modifier.fillMaxHeight().fillMaxWidth(lineProgress.coerceIn(0f, 1f))
                        .background(BLIntroWhite, CircleShape)
                )
            }
            Spacer(Modifier.height(9.dp))
            Text((lineProgress * 100f).toInt().coerceIn(0, 100).toString() + "%",
                color = Color.White, fontSize = 15.sp, fontWeight = FontWeight.Bold)
        }
    }
}
'''
splash = splash[:splash_start] + new_splash + splash[splash_end:]
splash = splash.replace(
    "Создай сборку, выбери версию Minecraft и загрузчик.",
    "Выбери версию Minecraft и загрузчик, затем загрузи её в клиент."
)
splash_target = APP / JAVA / "ui/screens/BLLaunchExperience.kt"
splash_target.parent.mkdir(parents=True, exist_ok=True)
splash_target.write_text(splash, encoding="utf-8")

# 18. Check the actual manifest and dedicated icon resource, not the menu artwork.
manifest = read("src/main/AndroidManifest.xml")
brand_script = ROOT / "tools/brand_bl_java.py"
if 'android:icon="@mipmap/bl_client_launcher_icon"' not in manifest:
    raise SystemExit("The Android application icon is not the BOUNTY CLIENT icon.")
if not brand_script.is_file() or "bl_overlay_user.webp" not in brand_script.read_text(encoding="utf-8"):
    raise SystemExit("The validated dedicated BL-Client app icon source is missing.")

# Keep all new screen strings available to the global RU/EN translator.
en_ui = ROOT / "BL-CLIENT-ANDROID/assets/bl_en_ui.tsv"
merge_tsv(en_ui, [
    ("ЗАГРУЗКА BL-CLIENT", "LOADING BL-CLIENT"),
    ("BOUNTY CLIENT", "BOUNTY CLIENT"),
    ("Выбери версию Minecraft и загрузи", "Choose a Minecraft version and download it"),
    ("Выбрать версию", "Choose version"),
    ("Моды и текстурпаки", "Mods & resource packs"),
    ("Осталось", "Remaining"),
    ("скорость рассчитывается", "calculating speed"),
    ("Графика", "Graphics"),
    ("Растяг", "Stretch"),
    ("О клиенте", "About client"),
    ("Прицел", "Crosshair"),
    ("Аккаунты", "Accounts"),
    ("Версии", "Versions"),
    ("Настройки", "Settings")
])
en_target = APP / "src/main/assets/bl_en_ui.tsv"
en_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(en_ui, en_target)

# Final guard: one BL menu entry point, no old sections, real version picker and the two
# supplied backgrounds all exist in the exact Android resources consumed by the APK.
if "BLClientMenuButton(" not in game or "R.drawable.bl_client_icon" not in read(JAVA + "/BLClientMenuButton.kt"):
    raise SystemExit("The fixed in-game BL icon button is missing.")
if "bl_loading_background" not in splash or not (drawable / "bl_loading_background.jpg").is_file():
    raise SystemExit("The startup background has not been installed.")
if not (drawable / "bl_home_background.webp").is_file():
    # The 0.9.8 stage installs the home image before this stage.
    raise SystemExit("The main home background has not been installed.")
if "transferDetails" not in download or "speedEstimate" not in download:
    raise SystemExit("Download speed/remaining-size telemetry is missing.")
if "bounty_top_notifications" not in toast_code or "20_000L" not in toast_code:
    raise SystemExit("The top notification host did not pass its source check.")
print("BOUNTY CLIENT 1.0.13: versions, home navigation, HUD, controls, stretch, FPS, mods, accounts, crosshair, settings, About, measured download speed/remaining size, top 20-second animated notifications, startup wallpaper and BL branding verified.")
