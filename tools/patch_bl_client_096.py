#!/usr/bin/env python3
"""BOUNTY CLIENT 0.9.6 core corrections."""
from pathlib import Path
import re, shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel):
    p = APP / rel
    if not p.is_file():
        raise SystemExit("missing required source: " + rel)
    return p.read_text(encoding="utf-8")

def write(rel, text):
    p = APP / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")

def once(src, old, new, label):
    n = src.count(old)
    if n == 0 and new in src:
        return src
    if n != 1:
        raise SystemExit(f"{label}: expected 1 anchor, found {n}")
    return src.replace(old, new, 1)

# Hard-lock both app shells to landscape, including runtime re-entry.
manifest = read("src/main/AndroidManifest.xml")
for activity in (".MainActivity", ".GameActivity"):
    pattern = rf'(<activity\b(?=[^>]*android:name="{re.escape(activity)}")[^>]*android:screenOrientation=")[^"]+(")'
    manifest, n = re.subn(pattern, r'\1landscape\2', manifest, count=1, flags=re.S)
    if n != 1:
        raise SystemExit("screenOrientation attribute not found for " + activity)
write("src/main/AndroidManifest.xml", manifest)

for rel, method in (
    ("src/main/java/com/israadev/nuxlauncher/MainActivity.kt", "main"),
    ("src/main/java/com/israadev/nuxlauncher/GameActivity.kt", "game")
):
    s = read(rel)
    if "import android.content.pm.ActivityInfo" not in s:
        s = s.replace("package com.israadev.nuxlauncher\n",
                      "package com.israadev.nuxlauncher\n\nimport android.content.pm.ActivityInfo\n", 1)
    anchor = "    override fun onCreate(savedInstanceState: Bundle?) {\n        super.onCreate(savedInstanceState)\n"
    repl = anchor + "        requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_LANDSCAPE\n"
    s = once(s, anchor, repl, method + " forced landscape")
    if method == "main":
        s = once(
            s,
            "    override fun onResume() {\n        super.onResume()\n",
            "    override fun onResume() {\n        super.onResume()\n        requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_LANDSCAPE\n",
            "main resume landscape"
        )
    write(rel, s)

if "instances: List<Instance>" not in read("src/main/java/com/israadev/nuxlauncher/ui/screens/BLHomeScene.kt"):
    # Home layout follows the real aspect ratio so phone/tablet both use the same wide shell.
    home = read("src/main/java/com/israadev/nuxlauncher/ui/screens/BLHomeScene.kt")
    home = home.replace("if (maxWidth >= 500.dp)", "if (maxWidth > maxHeight * 1.12f)")
    home = home.replace("if (maxWidth >= 620.dp)", "if (maxWidth > maxHeight * 1.12f)")
    if "maxWidth > maxHeight * 1.12f" not in home:
        raise SystemExit("home aspect-ratio breakpoint wasn't found")
    write("src/main/java/com/israadev/nuxlauncher/ui/screens/BLHomeScene.kt", home)
    
    
else:
    print("0.9.8 home uses BoxWithConstraints on the landscape screen")

settings = read("src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt")
settings = settings.replace("val chipNav = embedded && compactNav", "val chipNav = false")
# Remove the legacy FOV-only switch. The separate Stretch screen installs a real projection mod.
settings = re.sub(
    r'\s*SettingsGroup\("Растяг игрового мира"\)\s*\{[\s\S]*?\n\s*\}\s*(?=BLSettingsGroup\("Драйверы и графический API"\))',
    "\n",
    settings,
    count=1
)
if 'title = "Расширенный обзор мира"' in settings:
    raise SystemExit("legacy FOV Stretch switch remains visible")
# Remove the old About/licence action but keep General help, logs, storage and reset.
settings = re.sub(
    r'\s*SettingActionRow\(\s*title = "Tentang & lisensi",[\s\S]*?\)\s*',
    "\n",
    settings,
    count=1
)
if 'title = "Tentang & lisensi"' in settings or 'SettingsPage("Tentang"' in settings:
    raise SystemExit("About settings text remains")
write("src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt", settings)

# The splash asset is decoded from assets on an IO dispatcher, with a black fallback.
source_bg = ROOT / "BL-CLIENT-ANDROID/assets/bl_loading_background.jpg"
if not source_bg.is_file():
    raise SystemExit("loading background source file missing")
assets = APP / "src/main/assets"
assets.mkdir(parents=True, exist_ok=True)
shutil.copy2(source_bg, assets / "bl_loading_background.jpg")

loading = r"""package com.israadev.nuxlauncher.ui.components

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import androidx.compose.animation.core.*
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Close
import androidx.compose.material3.Icon
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.ui.components.clickable
import com.israadev.nuxlauncher.ui.i18n.Text
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

@Composable
fun GameLoadingOverlay(
    visible: Boolean,
    instanceName: String,
    latestLog: String,
    onClose: () -> Unit,
    modifier: Modifier = Modifier,
    showClose: Boolean = true,
    mcVersion: String = "",
    loaderLabel: String = ""
) {
    if (!visible) return
    val context = LocalContext.current
    var background by remember(context) { mutableStateOf<ImageBitmap?>(null) }
    LaunchedEffect(context) {
        background = withContext(Dispatchers.IO) {
            runCatching {
                context.assets.open("bl_loading_background.jpg").use { input ->
                    val options = BitmapFactory.Options().apply {
                        inPreferredConfig = Bitmap.Config.RGB_565
                        inSampleSize = 1
                    }
                    BitmapFactory.decodeStream(input, null, options)?.asImageBitmap()
                }
            }.getOrNull()
        }
    }

    val transition = rememberInfiniteTransition(label = "bl-loading")
    val phase by transition.animateFloat(
        initialValue = -0.34f,
        targetValue = 1.34f,
        animationSpec = infiniteRepeatable(
            animation = tween(1350, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "bl-loading-sweep"
    )

    BoxWithConstraints(modifier.fillMaxSize().background(Color(0xFF06070B))) {
        background?.let {
            Image(it, contentDescription = null, contentScale = ContentScale.Crop, modifier = Modifier.fillMaxSize())
        }
        Box(Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.38f)))
        if (showClose) {
            Box(
                Modifier.align(Alignment.TopEnd).padding(18.dp).size(38.dp)
                    .clip(RoundedCornerShape(12.dp))
                    .background(Color.Black.copy(alpha = 0.52f))
                    .border(1.dp, Color.White.copy(alpha = 0.48f), RoundedCornerShape(12.dp))
                    .clickable(onClick = onClose),
                contentAlignment = Alignment.Center
            ) {
                Icon(Icons.Outlined.Close, contentDescription = "Выйти из загрузки",
                    tint = Color.White, modifier = Modifier.size(19.dp))
            }
        }

        val h = maxHeight.value
        Column(
            Modifier.align(Alignment.Center).fillMaxWidth(0.82f),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Text(
                "BL",
                color = Color.White,
                fontSize = (h * 0.27f).coerceIn(76f, 148f).sp,
                fontWeight = FontWeight.Black,
                fontFamily = FontFamily.Monospace,
                letterSpacing = (-7).sp,
                textAlign = TextAlign.Center,
                modifier = Modifier.drawBehind {
                    drawRoundRect(Color.White.copy(alpha = 0.32f),
                        style = Stroke(width = 1.1.dp.toPx()),
                        cornerRadius = androidx.compose.ui.geometry.CornerRadius(12.dp.toPx()))
                }.padding(horizontal = 16.dp, vertical = 2.dp)
            )
            Text(
                "BOUNTY CLIENT",
                color = Color.White.copy(alpha = 0.92f),
                fontSize = (h * 0.034f).coerceIn(12f, 17f).sp,
                fontWeight = FontWeight.ExtraBold,
                letterSpacing = 2.2.sp,
                maxLines = 1
            )
            Text(
                listOf(instanceName, mcVersion, loaderLabel).filter { it.isNotBlank() }.joinToString("  •  "),
                color = Color.White.copy(alpha = 0.75f),
                fontSize = 11.sp,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                textAlign = TextAlign.Center
            )
            val track = RoundedCornerShape(20.dp)
            Box(
                Modifier.fillMaxWidth(0.76f).height(7.dp).clip(track)
                    .background(Color.Black.copy(alpha = 0.56f))
                    .border(1.dp, Color.White.copy(alpha = 0.54f), track)
            ) {
                BoxWithConstraints(Modifier.fillMaxSize()) {
                    Box(
                        Modifier.offset(x = maxWidth * phase).width(maxWidth * 0.28f)
                            .fillMaxHeight().clip(track).background(Color.White)
                    )
                }
            }
            Text(
                latestLog.ifBlank { "Подготовка игрового клиента…" },
                color = Color.White.copy(alpha = 0.86f),
                fontSize = 11.sp,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
                textAlign = TextAlign.Center
            )
        }
    }
}
"""
write("src/main/java/com/israadev/nuxlauncher/ui/components/GameLoadingOverlay.kt", loading)

# Default HUD: store the old default implementation for migration, then use WASD buttons.
layout = read("src/main/java/com/israadev/nuxlauncher/core/controls/ControlLayoutManager.kt")
a = layout.find("    fun getDefaultButtons(): List<CustomControlButton> {")
b = layout.find("    /** Layout yang tersimpan masih persis", a)
if a < 0 or b < 0:
    raise SystemExit("getDefaultButtons block not found")
old_func = layout[a:b].replace(
    "    fun getDefaultButtons(): List<CustomControlButton> {",
    "    private fun oldJoystickDefaultButtons(): List<CustomControlButton> {",
    1
)
new_func = r"""    fun getDefaultButtons(): List<CustomControlButton> {
        return listOf(
            CustomControlButton(id = "sys_fps", name = "FPS", xPercent = 10f, yPercent = 8f,
                widthDp = 104, heightDp = 28, opacity = 0.92f, cornerRadiusDp = 14,
                isSystem = true, systemAction = "FPS"),
            CustomControlButton(id = "key_esc", name = "ESC", keyCode = LwjglGlfwKeycode.GLFW_KEY_ESCAPE,
                xPercent = 37f, yPercent = 8f, widthDp = 44, heightDp = 36, opacity = 0.92f, cornerRadiusDp = 10),
            CustomControlButton(id = "key_t", name = "T", keyCode = LwjglGlfwKeycode.GLFW_KEY_T,
                xPercent = 43f, yPercent = 8f, widthDp = 42, heightDp = 36, opacity = 0.92f, cornerRadiusDp = 10,
                showMode = ControlShowMode.GAME),
            CustomControlButton(id = "key_inv", name = "E", keyCode = LwjglGlfwKeycode.GLFW_KEY_E,
                xPercent = 49f, yPercent = 8f, widthDp = 42, heightDp = 36, opacity = 0.92f, cornerRadiusDp = 10),
            CustomControlButton(id = "key_f5", name = "F5", keyCode = LwjglGlfwKeycode.GLFW_KEY_F5,
                xPercent = 55f, yPercent = 8f, widthDp = 42, heightDp = 36, opacity = 0.92f, cornerRadiusDp = 10,
                showMode = ControlShowMode.GAME),
            CustomControlButton(id = "sys_bl_menu", name = "BL", xPercent = 80f, yPercent = 8f,
                widthDp = 34, heightDp = 34, opacity = 0.96f, cornerRadiusDp = 10,
                isSystem = true, systemAction = "BL_MENU"),
            CustomControlButton(id = "sys_keyboard", name = "KEY", xPercent = 88f, yPercent = 8f,
                widthDp = 34, heightDp = 34, opacity = 0.92f, cornerRadiusDp = 17,
                isSystem = true, systemAction = "KEYBOARD"),
            CustomControlButton(id = "sys_close", name = "MENU", xPercent = 96f, yPercent = 8f,
                widthDp = 34, heightDp = 34, opacity = 0.96f, cornerRadiusDp = 17,
                isSystem = true, systemAction = "MENU"),

            CustomControlButton(id = "key_w", name = "W", keyCode = LwjglGlfwKeycode.GLFW_KEY_W,
                xPercent = 12f, yPercent = 67f, widthDp = 46, heightDp = 46, opacity = 0.92f,
                cornerRadiusDp = 11, showMode = ControlShowMode.GAME),
            CustomControlButton(id = "key_a", name = "A", keyCode = LwjglGlfwKeycode.GLFW_KEY_A,
                xPercent = 6.5f, yPercent = 78f, widthDp = 46, heightDp = 46, opacity = 0.92f,
                cornerRadiusDp = 11, showMode = ControlShowMode.GAME),
            CustomControlButton(id = "key_s", name = "S", keyCode = LwjglGlfwKeycode.GLFW_KEY_S,
                xPercent = 12f, yPercent = 89f, widthDp = 46, heightDp = 46, opacity = 0.92f,
                cornerRadiusDp = 11, showMode = ControlShowMode.GAME),
            CustomControlButton(id = "key_d", name = "D", keyCode = LwjglGlfwKeycode.GLFW_KEY_D,
                xPercent = 17.5f, yPercent = 78f, widthDp = 46, heightDp = 46, opacity = 0.92f,
                cornerRadiusDp = 11, showMode = ControlShowMode.GAME),
            CustomControlButton(id = "key_shift_menu", name = "SHIFT", keyCode = LwjglGlfwKeycode.GLFW_KEY_LEFT_SHIFT,
                isToggle = true, xPercent = 23.5f, yPercent = 91f, widthDp = 58, heightDp = 40,
                opacity = 0.90f, cornerRadiusDp = 10, showMode = ControlShowMode.MENU),
            CustomControlButton(id = "key_sprint", name = "CTRL", keyCode = LwjglGlfwKeycode.GLFW_KEY_LEFT_CONTROL,
                isToggle = true, xPercent = 23.5f, yPercent = 65f, widthDp = 58, heightDp = 40,
                opacity = 0.90f, cornerRadiusDp = 10, showMode = ControlShowMode.GAME),

            CustomControlButton(id = "mouse_attack", name = "ЛКМ", isMouseButton = true,
                mouseButton = LwjglGlfwKeycode.GLFW_MOUSE_BUTTON_LEFT, xPercent = 84f, yPercent = 61f,
                widthDp = 68, heightDp = 68, opacity = 0.92f, cornerRadiusDp = 34,
                showMode = ControlShowMode.GAME),
            CustomControlButton(id = "mouse_use", name = "ПКМ", isMouseButton = true,
                mouseButton = LwjglGlfwKeycode.GLFW_MOUSE_BUTTON_RIGHT, xPercent = 75f, yPercent = 83f,
                widthDp = 58, heightDp = 58, opacity = 0.92f, cornerRadiusDp = 29,
                showMode = ControlShowMode.GAME),
            CustomControlButton(id = "key_jump", name = "SPACE", keyCode = LwjglGlfwKeycode.GLFW_KEY_SPACE,
                xPercent = 92f, yPercent = 82f, widthDp = 64, heightDp = 52, opacity = 0.92f,
                cornerRadiusDp = 12, showMode = ControlShowMode.GAME),
            CustomControlButton(id = "widget_scroll", name = "HOTBAR", isScroll = true,
                xPercent = 97f, yPercent = 39f, widthDp = 38, heightDp = 82, opacity = 0.92f,
                cornerRadiusDp = 11, showMode = ControlShowMode.GAME)
        )
    }

"""
layout = layout[:a] + new_func + old_func + layout[b:]
# Extend the existing migration predicate without dropping older 0.8.9/0.9.0 checks.
migration_start = layout.find("private fun isUntouchedDefault")
migration_end = layout.find("private fun previousDefaultButtons", migration_start)
if migration_start < 0 or migration_end < 0:
    raise SystemExit("HUD migration predicate boundaries not found")
migration = layout[migration_start:migration_end]
if "oldJoystickDefaultButtons()" not in migration:
    needle = "list == previousDefaultButtons()"
    if needle not in migration:
        raise SystemExit("HUD migration predicate does not contain previousDefaultButtons()")
    migration = migration.replace(
        needle,
        "list == previousDefaultButtons() || list == oldJoystickDefaultButtons()",
        1
    )
layout = layout[:migration_start] + migration + layout[migration_end:]
write("src/main/java/com/israadev/nuxlauncher/core/controls/ControlLayoutManager.kt", layout)

# Restrict quick button colours to the monochrome palette.
look = read("src/main/java/com/israadev/nuxlauncher/core/controls/ControlLook.kt")
a = look.find("    val PALETTE: List<Int> = listOf(")
if a >= 0:
    b = look.find("\n    /**", a)
    if b < 0:
        raise SystemExit("ControlLook palette closing point missing")
    palette = """    val PALETTE: List<Int> = listOf(
        0xFF080A0D,
        0xFF252B33,
        0xFF697380,
        0xFFB8C0CA,
        0xFFFFFFFF
    ).map { it.toInt() }
"""
    look = look[:a] + palette + look[b:]
write("src/main/java/com/israadev/nuxlauncher/core/controls/ControlLook.kt", look)

# Control button interactions become monochrome.
skin = read("src/main/java/com/israadev/nuxlauncher/ui/control/ControlSkin.kt")
skin = skin.replace("val Yellow = Color(0xFFFFD60A)", "val Yellow = Color.White")
skin = skin.replace("val YellowSoft = Color(0xFFFFE566)", "val YellowSoft = Color.White")
write("src/main/java/com/israadev/nuxlauncher/ui/control/ControlSkin.kt", skin)

# Add a dedicated system button to open the eight-column BL-Menu.
overlay = read("src/main/java/com/israadev/nuxlauncher/ui/control/ControlOverlay.kt")
overlay = once(
    overlay,
    "    onOpenMenu: () -> Unit,\n",
    "    onOpenMenu: () -> Unit,\n    onOpenBLMenu: () -> Unit = onOpenMenu,\n",
    "BL menu callback"
)
menu_anchor = """                    "MENU", "CLOSE" -> PlacedAt(buttonsAsWindows, left, top) { place ->
                        MenuPillButton(
                            btn = btn,
                            modifier = place,
                            uiHidden = !controlsVisible,
                            onMenu = onOpenMenu,
                            onToggleUi = onToggleControls
                        )
                    }"""
overlay = once(
    overlay,
    menu_anchor,
    menu_anchor + """
                    "BL_MENU" -> PlacedAt(buttonsAsWindows, left, top) { place ->
                        SystemIconButton(btn, place, onTap = onOpenBLMenu)
                    }""",
    "BL menu system action"
)
write("src/main/java/com/israadev/nuxlauncher/ui/control/ControlOverlay.kt", overlay)

# --------------------------------------------------------------------------------------
# Add simple persisted crosshair and Stretch settings models and real settings pages.
# --------------------------------------------------------------------------------------
crosshair_prefs = r"""package com.israadev.nuxlauncher.core.settings

import android.content.Context

data class BLCrosshairConfig(
    val enabled: Boolean = false,
    val shape: String = "cross",
    val sizeDp: Float = 12f,
    val thicknessDp: Float = 2f,
    val gapDp: Float = 4f,
    val opacity: Float = 0.90f,
    val colorId: String = "white"
)

object BLCrosshairPrefs {
    private const val PREFS = "bl_client_crosshair"
    fun load(context: Context): BLCrosshairConfig {
        val p = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        return BLCrosshairConfig(
            p.getBoolean("enabled", false),
            p.getString("shape", "cross") ?: "cross",
            p.getFloat("size", 12f).coerceIn(3f, 28f),
            p.getFloat("thickness", 2f).coerceIn(1f, 6f),
            p.getFloat("gap", 4f).coerceIn(0f, 12f),
            p.getFloat("opacity", 0.90f).coerceIn(0.15f, 1f),
            p.getString("color", "white") ?: "white"
        )
    }
    fun save(context: Context, c: BLCrosshairConfig) {
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
            .putBoolean("enabled", c.enabled).putString("shape", c.shape)
            .putFloat("size", c.sizeDp.coerceIn(3f, 28f))
            .putFloat("thickness", c.thicknessDp.coerceIn(1f, 6f))
            .putFloat("gap", c.gapDp.coerceIn(0f, 12f))
            .putFloat("opacity", c.opacity.coerceIn(0.15f, 1f))
            .putString("color", c.colorId).apply()
    }
}
"""
write(JAVA + "/core/settings/BLCrosshairPrefs.kt", crosshair_prefs)

stretch_prefs = r"""package com.israadev.nuxlauncher.core.settings

import android.content.Context
import java.io.File
import java.util.Locale

data class BLStretchConfig(val enabled: Boolean = false, val targetAspect: Float = 4f / 3f)

object BLStretchPrefs {
    private const val PREFS = "bl_client_stretch"
    fun load(context: Context): BLStretchConfig {
        val p = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        return BLStretchConfig(
            p.getBoolean("enabled", false),
            p.getFloat("target_aspect", 4f / 3f).coerceIn(1.20f, 2.40f)
        )
    }
    fun save(context: Context, c: BLStretchConfig) {
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
            .putBoolean("enabled", c.enabled)
            .putFloat("target_aspect", c.targetAspect.coerceIn(1.20f, 2.40f))
            .apply()
    }
}

object BountyStretchInstaller {
    private const val ASSET = "bl_client_stretch_fabric_1.21.jar"
    private const val MANAGED_JAR = "bl-client-stretch-fabric-1.21.jar"

    fun prepare(context: Context, loader: String, mcVersion: String, gameDir: File, config: BLStretchConfig): Boolean {
        val supported = loader.equals("fabric", true) && mcVersion == "1.21"
        val target = File(gameDir, "mods/" + MANAGED_JAR)
        val properties = File(gameDir, "config/bl_client_stretch.properties")
        if (!config.enabled) {
            runCatching { target.delete() }
            runCatching { properties.delete() }
            return true
        }
        if (!supported) {
            runCatching { target.delete() }
            runCatching { properties.delete() }
            return false
        }
        return runCatching {
            target.parentFile?.mkdirs()
            context.assets.open(ASSET).use { input ->
                target.outputStream().use { output -> input.copyTo(output) }
            }
            properties.parentFile?.mkdirs()
            val metrics = context.resources.displayMetrics
            val baseAspect = maxOf(metrics.widthPixels, metrics.heightPixels).toFloat() /
                minOf(metrics.widthPixels, metrics.heightPixels).coerceAtLeast(1).toFloat()
            val multiplier = (config.targetAspect / baseAspect).coerceIn(0.35f, 1.25f)
            properties.writeText("enabled=true\nratio=" + String.format(Locale.US, "%.5f", multiplier) + "\n")
            true
        }.getOrElse { false }
    }
}
"""
write(JAVA + "/core/settings/BLStretchPrefs.kt", stretch_prefs)

crosshair_screen = r"""package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Slider
import androidx.compose.material3.Switch
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.core.settings.BLCrosshairConfig
import com.israadev.nuxlauncher.core.settings.BLCrosshairPrefs
import com.israadev.nuxlauncher.ui.theme.amberGlass

@Composable
fun BLCrosshairSettingsScreen(onNavigateBack: () -> Unit, modifier: Modifier = Modifier) {
    val context = LocalContext.current
    var cfg by remember(context) { mutableStateOf(BLCrosshairPrefs.load(context)) }
    fun update(next: BLCrosshairConfig) { cfg = next; BLCrosshairPrefs.save(context, next) }
    val shape = RoundedCornerShape(18.dp)
    Column(Modifier.fillMaxSize().background(Color.Black).padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("Прицел", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 21.sp)
                Text("Настройка прицела поверх игрового мира.", color = Color.White.copy(alpha = 0.62f), fontSize = 12.sp)
            }
            Box(Modifier.clip(RoundedCornerShape(12.dp)).background(Color.White).clickable(onClick = onNavigateBack).padding(horizontal = 16.dp, vertical = 9.dp)) {
                Text("Назад", color = Color.Black, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            }
        }
        Column(Modifier.fillMaxWidth().clip(shape).amberGlass(shape).padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("Показывать прицел", color = Color.White, fontWeight = FontWeight.SemiBold)
                    Text("Отображается только во время игры, скрывается в чате и инвентаре.", color = Color.White.copy(alpha = 0.60f), fontSize = 11.sp)
                }
                Switch(checked = cfg.enabled, onCheckedChange = { update(cfg.copy(enabled = it)) })
            }
        }
        Column(Modifier.fillMaxWidth().clip(shape).amberGlass(shape).padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Форма", color = Color.White, fontWeight = FontWeight.Bold)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf("cross" to "Крест", "dot" to "Точка", "circle" to "Круг").forEach { (id, label) ->
                    val active = cfg.shape == id
                    Box(Modifier.clip(RoundedCornerShape(10.dp)).background(if (active) Color.White else Color.Black.copy(alpha = 0.35f))
                        .border(1.dp, Color.White.copy(alpha = if (active) 1f else 0.25f), RoundedCornerShape(10.dp))
                        .clickable { update(cfg.copy(shape = id)) }.padding(horizontal = 14.dp, vertical = 9.dp)) {
                        Text(label, color = if (active) Color.Black else Color.White, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                    }
                }
            }
            Text("Размер: " + cfg.sizeDp.toInt() + " dp", color = Color.White, fontSize = 12.sp)
            Slider(value = cfg.sizeDp, onValueChange = { update(cfg.copy(sizeDp = it)) }, valueRange = 3f..28f)
            Text("Толщина: " + cfg.thicknessDp.toInt() + " dp", color = Color.White, fontSize = 12.sp)
            Slider(value = cfg.thicknessDp, onValueChange = { update(cfg.copy(thicknessDp = it)) }, valueRange = 1f..6f)
            Text("Зазор: " + cfg.gapDp.toInt() + " dp", color = Color.White, fontSize = 12.sp)
            Slider(value = cfg.gapDp, onValueChange = { update(cfg.copy(gapDp = it)) }, valueRange = 0f..12f)
            Text("Прозрачность: " + (cfg.opacity * 100).toInt() + "%", color = Color.White, fontSize = 12.sp)
            Slider(value = cfg.opacity, onValueChange = { update(cfg.copy(opacity = it)) }, valueRange = 0.15f..1f)
            Text("Цвет", color = Color.White, fontWeight = FontWeight.Bold)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf("white" to "Белый", "black" to "Чёрный", "graphite" to "Графит").forEach { (id, label) ->
                    val active = cfg.colorId == id
                    Box(Modifier.clip(RoundedCornerShape(10.dp)).background(if (active) Color.White else Color.Black.copy(alpha = 0.35f))
                        .border(1.dp, Color.White.copy(alpha = 0.25f), RoundedCornerShape(10.dp))
                        .clickable { update(cfg.copy(colorId = id)) }.padding(horizontal = 14.dp, vertical = 9.dp)) {
                        Text(label, color = if (active) Color.Black else Color.White, fontSize = 12.sp)
                    }
                }
            }
        }
    }
}
"""
write("src/main/java/com/israadev/nuxlauncher/ui/screens/BLCrosshairSettingsScreen.kt", crosshair_screen)

stretch_screen = r"""package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Switch
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.core.instance.InstanceManager
import com.israadev.nuxlauncher.core.settings.BLStretchPrefs
import com.israadev.nuxlauncher.ui.theme.amberGlass

@Composable
fun BLStretchSettingsScreen(onNavigateBack: () -> Unit, modifier: Modifier = Modifier) {
    val context = LocalContext.current
    var cfg by remember(context) { mutableStateOf(BLStretchPrefs.load(context)) }
    val selectedInstance by InstanceManager.selectedInstance.collectAsState()
    fun update(enabled: Boolean = cfg.enabled, targetAspect: Float = cfg.targetAspect) {
        cfg = cfg.copy(enabled = enabled, targetAspect = targetAspect)
        BLStretchPrefs.save(context, cfg)
    }
    val supported = selectedInstance?.let { it.loader.equals("fabric", true) && it.mcVersion == "1.21" } == true
    val shape = RoundedCornerShape(18.dp)
    Column(Modifier.fillMaxSize().background(Color.Black).padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("Stretch", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 21.sp)
                Text("Меняет проекцию только игрового мира.", color = Color.White.copy(alpha = 0.62f), fontSize = 12.sp)
            }
            Box(Modifier.clip(RoundedCornerShape(12.dp)).background(Color.White).clickable(onClick = onNavigateBack).padding(horizontal = 16.dp, vertical = 9.dp)) {
                Text("Назад", color = Color.Black, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            }
        }
        Column(Modifier.fillMaxWidth().clip(shape).amberGlass(shape).padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("Растяг игрового мира", color = Color.White, fontWeight = FontWeight.SemiBold)
                    Text("HUD, чат, инвентарь, рука и меню сохраняют обычную проекцию.", color = Color.White.copy(alpha = 0.62f), fontSize = 11.sp)
                }
                Switch(checked = cfg.enabled, onCheckedChange = { update(enabled = it) })
            }
            Text(
                if (supported) "Совместимость: Fabric · Minecraft 1.21"
                else "Точный world-only Stretch в этой сборке доступен только для Fabric 1.21. Для других версий он не будет включён.",
                color = if (supported) Color.White else Color.White.copy(alpha = 0.58f), fontSize = 11.sp
            )
        }
        Column(Modifier.fillMaxWidth().clip(shape).amberGlass(shape).padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Соотношение игрового мира", color = Color.White, fontWeight = FontWeight.Bold)
            listOf(4f / 3f to "4:3", 5f / 4f to "5:4", 16f / 10f to "16:10", 16f / 9f to "16:9").forEach { (ratio, label) ->
                val active = kotlin.math.abs(cfg.targetAspect - ratio) < 0.01f
                Row(
                    Modifier.fillMaxWidth().clip(RoundedCornerShape(10.dp))
                        .background(if (active) Color.White else Color.Black.copy(alpha = 0.30f))
                        .border(1.dp, Color.White.copy(alpha = if (active) 0.9f else 0.2f), RoundedCornerShape(10.dp))
                        .clickable { update(targetAspect = ratio) }.padding(horizontal = 12.dp, vertical = 10.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(label, color = if (active) Color.Black else Color.White, fontWeight = FontWeight.SemiBold)
                    Spacer(Modifier.weight(1f))
                    if (active) Text("ВЫБРАНО", color = Color.Black, fontSize = 9.sp, fontWeight = FontWeight.Bold)
                }
            }
            Text("Применяется при запуске. Поддержка других версий будет добавлена отдельно после проверки проекции.", color = Color.White.copy(alpha = 0.58f), fontSize = 11.sp)
        }
    }
}
"""
write("src/main/java/com/israadev/nuxlauncher/ui/screens/BLStretchSettingsScreen.kt", stretch_screen)

# Copy the prepared BOUNTY-owned screens and the version-aware HUD pack manager.
for source_name in ("BountyHudPackManager.kt",):
    source = ROOT / "BL-CLIENT-ANDROID" / source_name
    if not source.is_file():
        raise SystemExit("Required BOUNTY HUD manager source is missing: " + source_name)
    target = APP / "src/main/java/com/israadev/nuxlauncher/core/resourcepack" / source_name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

for source_name in ("BLFpsSettingsScreen.kt", "BLThemesScreen.kt", "BLTexturesScreen.kt"):
    source = ROOT / "BL-CLIENT-ANDROID" / source_name
    if not source.is_file():
        raise SystemExit("Required BOUNTY screen source is missing: " + source_name)
    shutil.copy2(source, APP / "src/main/java/com/israadev/nuxlauncher/ui/screens" / source_name)

# The upstream branding patch already inserts the draggable resize grip, and 0.9.0
# upgrades it to the shared validated ControlLimits. Do not inject a second grip here:
# the old 0.9.6 text anchor used the upstream Indonesian comment, while the actual
# patched editor has a Russian comment and an existing Box content lambda.
editor = read("src/main/java/com/israadev/nuxlauncher/ui/screens/CustomGuiEditorScreen.kt")
if editor.count("BL_OVERLAY_RESIZE_GRIP") != 1:
    raise SystemExit("HUD resize grip must exist exactly once before 0.9.6")
if "ControlLimits.MAX_WIDTH_DP" not in editor or "ControlLimits.MAX_HEIGHT_DP" not in editor:
    raise SystemExit("HUD resize grip is missing validated width/height limits")
write("src/main/java/com/israadev/nuxlauncher/ui/screens/CustomGuiEditorScreen.kt", editor)

# Add the crosshair rail item.
chrome = read("src/main/java/com/israadev/nuxlauncher/ui/screens/BLLauncherChrome.kt")
if 'Item("Прицел", "crosshair"' not in chrome:
    chrome = once(chrome,
        '        Item("FPS", "fps", Icons.Outlined.Speed),\n',
        '        Item("FPS", "fps", Icons.Outlined.Speed),\n        Item("Прицел", "crosshair", Icons.Outlined.CenterFocusStrong),\n',
        "crosshair navigation item")
write("src/main/java/com/israadev/nuxlauncher/ui/screens/BLLauncherChrome.kt", chrome)

# Dashboard route mapping: the two tools are real screens, not aliases into Settings.
dashboard = read("src/main/java/com/israadev/nuxlauncher/ui/screens/DashboardScreen.kt")
dashboard = once(
    dashboard,
    "    fun startInstance(inst: Instance, requiredPackVerified: Boolean = false) {",
    "    fun startInstance(inst: Instance, requiredPackVerified: Boolean = false, hudPackVerified: Boolean = false) {",
    "HUD pack verification parameter"
)
for imp in (
    "import com.israadev.nuxlauncher.core.settings.BLStretchPrefs",
    "import com.israadev.nuxlauncher.core.settings.BountyStretchInstaller",
    "import com.israadev.nuxlauncher.core.resourcepack.BountyHudPackManager"
):
    if imp not in dashboard:
        dashboard = dashboard.replace(
            "package com.israadev.nuxlauncher.ui.screens\n",
            "package com.israadev.nuxlauncher.ui.screens\n\n" + imp + "\n",
            1
        )
dashboard = re.sub(r'"stretch"\s*->\s*\{[^{}]*\}', '"stretch" -> currentTab = "stretch"', dashboard)
dashboard = re.sub(r'"crosshair"\s*->\s*\{[^{}]*\}', '"crosshair" -> currentTab = "crosshair"', dashboard)
dashboard = dashboard.replace(
    '                            "mods" -> ModsScreen(',
    '''                            "crosshair" -> BLCrosshairSettingsScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
                            "stretch" -> BLStretchSettingsScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
                            "fps" -> BLFpsSettingsScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
                            "themes" -> BLThemesScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
                            "textures" -> BLTexturesScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
                            "modules" -> ModsScreen(
                                onNavigateBack = { currentTab = "home" },
                                onOpenAccounts = { currentTab = "accounts" },
                                onOpenSettings = { currentTab = "settings" },
                                initialType = "mods",
                                modifier = Modifier.fillMaxSize()
                            )
                            "mods" -> ModsScreen(''',
    1
)
dashboard = once(
    dashboard,
    """        } else {
            val targetRuntime = JavaRuntimeManager.getRecommendedRuntime(inst.mcVersion)""",
    """        } else if (!hudPackVerified) {
            val appContext = context.applicationContext
            scope.launch {
                val hudResult = withContext(Dispatchers.IO) {
                    BountyHudPackManager.ensureInstalled(
                        appContext,
                        InstanceManager.getInstanceGameDir(appContext, inst),
                        inst.mcVersion
                    )
                }
                if (hudResult.isFailure) {
                    Toast.makeText(
                        appContext,
                        "Не удалось установить BOUNTY HUD. Запуск продолжится с текущими текстурами.",
                        Toast.LENGTH_LONG
                    ).show()
                }
                startInstance(inst, requiredPackVerified = true, hudPackVerified = true)
            }
            return
        } else {
            val stretchConfig = BLStretchPrefs.load(context)
            val stretchGameDir = InstanceManager.getInstanceDir(context, inst)
            val stretchInstalled = BountyStretchInstaller.prepare(
                context = context,
                loader = inst.loader,
                mcVersion = inst.mcVersion,
                gameDir = stretchGameDir,
                config = stretchConfig
            )
            if (stretchConfig.enabled && !stretchInstalled) {
                Toast.makeText(context,
                    "Точный Stretch поддерживается этой сборкой только на Fabric 1.21.",
                    Toast.LENGTH_LONG).show()
            }
            val targetRuntime = JavaRuntimeManager.getRecommendedRuntime(inst.mcVersion)""",
    "install world-only Stretch before launch"
)
# Remove any leftover visible About dialog from the dashboard.
dashboard = dashboard.replace('    var showAboutDialog by remember { mutableStateOf(false) }\n', '')
dashboard = dashboard.replace('onOpenAbout = { showAboutDialog = true },', 'onOpenAbout = {},')
dashboard = re.sub(
    r'\s*// About & Open Source Licenses Dialog[\s\S]*?if \(showAboutDialog\) \{\s*NuxAboutDialog\([\s\S]*?\)\s*\}\s*',
    '\n',
    dashboard,
    count=1
)
if "showAboutDialog" in dashboard:
    raise SystemExit("Dashboard About state still exists")
write("src/main/java/com/israadev/nuxlauncher/ui/screens/DashboardScreen.kt", dashboard)

# Crosshair state is shared between launcher and game processes; render it only when the game cursor is captured.
game = read("src/main/java/com/israadev/nuxlauncher/GameActivity.kt")
if "import com.israadev.nuxlauncher.core.settings.BLCrosshairPrefs" not in game:
    game = game.replace(
        "import com.israadev.nuxlauncher.core.controls.ControlLayoutManager\n",
        "import com.israadev.nuxlauncher.core.controls.ControlLayoutManager\nimport com.israadev.nuxlauncher.core.settings.BLCrosshairPrefs\nimport com.israadev.nuxlauncher.core.settings.BLStretchPrefs\nimport com.israadev.nuxlauncher.core.settings.BountyStretchInstaller\n",
        1
    )
game = once(
    game,
    '    val mouseControlMode = if (launcherSettings.mouseControlMode == "CLICK") MouseControlMode.CLICK else MouseControlMode.SLIDE',
    """    var crosshairConfig by remember { mutableStateOf(BLCrosshairPrefs.load(context)) }
    LaunchedEffect(Unit) {
        while (isActive) {
            val fresh = withContext(Dispatchers.IO) { BLCrosshairPrefs.load(context) }
            if (fresh != crosshairConfig) crosshairConfig = fresh
            delay(1000L)
        }
    }
    val mouseControlMode = if (launcherSettings.mouseControlMode == "CLICK") MouseControlMode.CLICK else MouseControlMode.SLIDE""",
    "crosshair state observer"
)
if "override fun dispatchKeyEvent(event: KeyEvent)" not in game:
    game = once(
        game,
        "    override fun onCreate(savedInstanceState: Bundle?) {",
        """    override fun dispatchKeyEvent(event: KeyEvent): Boolean {
        if (BLClientBMenuHotkey.handle(this, event)) return true
        return super.dispatchKeyEvent(event)
    }

    override fun onCreate(savedInstanceState: Bundle?) {""",
        "B-Menu shortcut dispatch"
    )
crosshair_draw = """        if (crosshairConfig.enabled && gameCursorMode == CURSOR_DISABLED) {
            Canvas(Modifier.fillMaxSize()) {
                val cx = size.width / 2f
                val cy = size.height / 2f
                val arm = crosshairConfig.sizeDp * density
                val gap = crosshairConfig.gapDp * density
                val width = crosshairConfig.thicknessDp * density
                val a = crosshairConfig.opacity
                val tint = when (crosshairConfig.colorId) {
                    "black" -> Color.Black.copy(alpha = a)
                    "graphite" -> Color(0xFF697380).copy(alpha = a)
                    else -> Color.White.copy(alpha = a)
                }
                when (crosshairConfig.shape) {
                    "dot" -> drawCircle(tint, radius = maxOf(width, arm * 0.18f), center = Offset(cx, cy))
                    "circle" -> drawCircle(tint, radius = arm, center = Offset(cx, cy),
                        style = androidx.compose.ui.graphics.drawscope.Stroke(width = width))
                    else -> {
                        drawLine(tint, Offset(cx - gap - arm, cy), Offset(cx - gap, cy), strokeWidth = width)
                        drawLine(tint, Offset(cx + gap, cy), Offset(cx + gap + arm, cy), strokeWidth = width)
                        drawLine(tint, Offset(cx, cy - gap - arm), Offset(cx, cy - gap), strokeWidth = width)
                        drawLine(tint, Offset(cx, cy + gap), Offset(cx, cy + gap + arm), strokeWidth = width)
                    }
                }
            }
        }

"""
game = once(
    game,
    "        // 4. Tombol layar (gaya dan logikanya ada di ui/control/ControlOverlay.kt).",
    crosshair_draw + "        // 4. Tombol layar (gaya dan logikanya ada di ui/control/ControlOverlay.kt).",
    "crosshair draw layer"
)
# Real B-Menu toggle and dialog overlay.
game = once(
    game,
    "    var showInGameSettingsDialog by remember { mutableStateOf(false) }\n",
    "    var showInGameSettingsDialog by remember { mutableStateOf(false) }\n    var showBLMenu by remember { mutableStateOf(false) }\n",
    "BL menu state"
)
game = once(
    game,
    "    val touchSink = touchSinkState.value\n",
    """    val touchSink = touchSinkState.value
    DisposableEffect(Unit) {
        BLClientBMenuHotkey.setToggleHandler { showBLMenu = !showBLMenu }
        onDispose { BLClientBMenuHotkey.setToggleHandler(null) }
    }
""",
    "BL menu hotkey registration"
)
game = game.replace(
    "val overlayCoversGame = showInGameSettingsDialog || showExitConfirmDialog || isCustomGuiEditorActive || showLoadingOverlay || streamerEditorOpen",
    "val overlayCoversGame = showInGameSettingsDialog || showBLMenu || showExitConfirmDialog || isCustomGuiEditorActive || showLoadingOverlay || streamerEditorOpen"
)
game = game.replace(
    "LaunchedEffect(touchSink, showInGameSettingsDialog, isCustomGuiEditorActive, streamerEditorOpen)",
    "LaunchedEffect(touchSink, showInGameSettingsDialog, showBLMenu, isCustomGuiEditorActive, streamerEditorOpen)"
)
game = game.replace(
    "if (touchSink != null && (showInGameSettingsDialog || isCustomGuiEditorActive || streamerEditorOpen))",
    "if (touchSink != null && (showInGameSettingsDialog || showBLMenu || isCustomGuiEditorActive || streamerEditorOpen))"
)
game = once(
    game,
    "                    onOpenMenu = { showInGameSettingsDialog = true },\n                    inMenu = gameCursorMode != CURSOR_DISABLED",
    "                    onOpenMenu = { showInGameSettingsDialog = true },\n                    onOpenBLMenu = { showBLMenu = true },\n                    inMenu = gameCursorMode != CURSOR_DISABLED",
    "BL menu control open callback"
)
bmenu_overlay = """
        BLClientBMenu(
            visible = showBLMenu,
            instanceName = instanceName,
            mcVersion = mcVersion,
            controlsVisible = isControlVisible,
            stretchMinecraft = BLStretchPrefs.load(context).enabled,
            onDismiss = { showBLMenu = false },
            onOpenGameSettings = { showBLMenu = false; showInGameSettingsDialog = true },
            onRequestKeyboard = { isKeyboardRequested = true },
            onToggleControls = { isControlVisible = !isControlVisible },
            onOpenCustomGui = { showBLMenu = false; isCustomGuiEditorActive = true },
            onOpenConsoleLog = {
                showBLMenu = false
                fpsMode = FpsMode.SHOW_LOG
                isConsoleVisible = true
            },
            onToggleRecord = onToggleRecord,
            onStretchMinecraftChange = { enabled ->
                val cfg = BLStretchPrefs.load(context)
                BLStretchPrefs.save(context, cfg.copy(enabled = enabled))
            },
            onExitRequest = { showBLMenu = false; showExitConfirmDialog = true }
        )
"""
game = once(
    game,
    """            leftPanel = if (launcherSettings.streamerMode) streamerSidePanel else null
        )""",
    """            leftPanel = if (launcherSettings.streamerMode) streamerSidePanel else null
        )
""" + bmenu_overlay,
    "B-Menu dialog insertion"
)
# Remove the prior 0.9.5 FOV-only workaround. The proper Fabric mixin is responsible for Stretch.
game = re.sub(
    r'\s*val originalFovFile = File\(gameDir, "\.bl-world-fov-original"\)[\s\S]*?MCOptions\.apply \{',
    '\n                MCOptions.apply {',
    game,
    count=1
)
write("src/main/java/com/israadev/nuxlauncher/GameActivity.kt", game)

# Apply neutral accents consistently on the hand-built screens.
for rel in (
    "src/main/java/com/israadev/nuxlauncher/ui/screens/AccountsScreen.kt",
    "src/main/java/com/israadev/nuxlauncher/ui/screens/ModsScreen.kt",
    "src/main/java/com/israadev/nuxlauncher/ui/screens/CreateInstanceScreen.kt",
    "src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt",
    "src/main/java/com/israadev/nuxlauncher/ui/dialogs/GameMenuSheet.kt",
):
    s = read(rel)
    for old, new in (
        ("NuxColors.SageGreen", "Color.White"),
        ("NuxColors.ForestGreen", "Color.White"),
        ("NuxColors.MintGreen", "Color.White"),
        ("NuxColors.YellowPale", "Color.White.copy(alpha = 0.14f)"),
        ("NuxColors.Yellow", "Color.White"),
        ("NuxColors.SkyBlueDark", "Color.White"),
        ("NuxColors.PurpleDark", "Color.White"),
        ("NuxColors.ErrorRed", "Color.White"),
        ("AmberUi.AccentSoft", "Color.White"),
        ("AmberUi.AccentEdge", "Color.White"),
    ):
        s = s.replace(old, new)
    write(rel, s)

# Copy the compiled world-only Fabric module to app assets. The workflow builds it first.
stretch_jar = ROOT / "tools/bl-stretch-fabric/build/libs/bl-client-stretch-fabric-1.0.0.jar"
if not stretch_jar.is_file():
    raise SystemExit("world-only Stretch jar not found; build tools/bl-stretch-fabric before patch_096")
shutil.copy2(stretch_jar, assets / "bl_client_stretch_fabric_1.21.jar")

# BL-Menu: keep all eight columns visible in phone landscape and tablet layouts.
bmenu = read(JAVA + "/BLClientBMenu.kt")
bmenu = bmenu.replace(
    """            val columns = when {
                maxWidth >= 1150.dp -> 8
                maxWidth >= 950.dp -> 6
                maxWidth >= 680.dp -> 4
                maxWidth >= 520.dp -> 3
                else -> 2
            }""",
    """            val columns = when {
                maxWidth >= 700.dp -> 8
                maxWidth >= 520.dp -> 4
                else -> 2
            }"""
)
if "maxWidth >= 700.dp -> 8" not in bmenu:
    raise SystemExit("BL-Menu eight-column landscape rule was not applied")
write(JAVA + "/BLClientBMenu.kt", bmenu)

# Keep the separate Stretch and crosshair panels scrollable on compact landscape displays.
for rel in (
    "src/main/java/com/israadev/nuxlauncher/ui/screens/BLCrosshairSettingsScreen.kt",
    "src/main/java/com/israadev/nuxlauncher/ui/screens/BLStretchSettingsScreen.kt"
):
    page = read(rel)
    if "import androidx.compose.foundation.rememberScrollState" not in page:
        page = page.replace("import androidx.compose.foundation.layout.*\n",
                            "import androidx.compose.foundation.layout.*\nimport androidx.compose.foundation.rememberScrollState\nimport androidx.compose.foundation.verticalScroll\n", 1)
    page = page.replace(
        "Column(Modifier.fillMaxSize().background(Color.Black).padding(16.dp),",
        "Column(Modifier.fillMaxSize().background(Color.Black).verticalScroll(rememberScrollState()).padding(16.dp),",
        1
    )
    write(rel, page)

# Replace the inherited bottom bar with the requested landscape left navigation rail.
chrome = r"""package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.*
import androidx.compose.material3.Icon
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private val BLNavBlack = Color(0xFF080A0D)
private val BLNavSurface = Color(0xFF171C22)
private val BLNavLine = Color(0xFF343C46)
private val BLNavWhite = Color.White
private val BLNavMuted = Color(0xFFADB6C1)

fun blLauncherSidebarWidth(screenWidthDp: Int): Dp = when {
    screenWidthDp < 600 -> 70.dp
    screenWidthDp < 900 -> 82.dp
    else -> 94.dp
}

@Composable
fun BLLauncherSidebar(
    currentTab: String,
    width: Dp,
    modifier: Modifier = Modifier,
    onNavigate: (String) -> Unit
) {
    val items = listOf(
        MobileNavItem("Главная", "home", Icons.Outlined.Home),
        MobileNavItem("Версии", "versions", Icons.Outlined.ViewList),
        MobileNavItem("Управление", "gui_editor", Icons.Outlined.SportsEsports),
        MobileNavItem("Растяг", "stretch", Icons.Outlined.Tune),
        MobileNavItem("FPS", "fps", Icons.Outlined.Speed),
        MobileNavItem("Модули", "modules", Icons.Outlined.Extension),
        MobileNavItem("Аккаунты", "accounts", Icons.Outlined.Person),
        MobileNavItem("Темы", "themes", Icons.Outlined.Palette),
        MobileNavItem("Текстуры", "textures", Icons.Outlined.Image),
        MobileNavItem("Прицел", "crosshair", Icons.Outlined.CenterFocusStrong),
        MobileNavItem("Настройки", "settings", Icons.Outlined.Settings)
    )
    val selected = when (currentTab) {
        "create_instance" -> "versions"
        "instance_content", "mods" -> "modules"
        else -> currentTab
    }
    Column(
        modifier = modifier.width(width).fillMaxHeight()
            .background(BLNavBlack, RoundedCornerShape(topEnd = 18.dp, bottomEnd = 18.dp))
            .padding(horizontal = 5.dp, vertical = 7.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Image(
            painter = painterResource(com.israadev.nuxlauncher.R.drawable.bl_client_icon),
            contentDescription = "BOUNTY CLIENT",
            modifier = Modifier.size(31.dp)
        )
        Box(Modifier.fillMaxWidth().padding(vertical = 5.dp).height(1.dp).background(BLNavLine))
        Column(
            modifier = Modifier.fillMaxWidth().weight(1f).verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(3.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            items.forEach { item ->
                val active = selected == item.route
                Column(
                    Modifier.fillMaxWidth().height(39.dp).clip(RoundedCornerShape(10.dp))
                        .background(if (active) BLNavSurface else Color.Transparent)
                        .clickable { onNavigate(item.route) }
                        .padding(vertical = 3.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.Center
                ) {
                    Icon(
                        imageVector = item.icon,
                        contentDescription = item.label,
                        tint = if (active) BLNavWhite else BLNavMuted,
                        modifier = Modifier.size(17.dp)
                    )
                    Text(
                        item.label,
                        color = if (active) BLNavWhite else BLNavMuted,
                        fontSize = 8.sp,
                        fontWeight = if (active) FontWeight.Bold else FontWeight.Medium,
                        maxLines = 1
                    )
                }
            }
        }
    }
}

private data class MobileNavItem(
    val label: String,
    val route: String,
    val icon: androidx.compose.ui.graphics.vector.ImageVector
)
"""
write("src/main/java/com/israadev/nuxlauncher/ui/screens/BLLauncherChrome.kt", chrome)

for required_route in ('"fps" -> BLFpsSettingsScreen(', '"modules" -> ModsScreen(', '"themes" -> BLThemesScreen(', '"textures" -> BLTexturesScreen('):
    if required_route not in dashboard:
        raise SystemExit("Missing prepared navigation section: " + required_route)
if 'Item("О клиенте"' in chrome or '"about"' in chrome:
    raise SystemExit("About/licence navigation must not be visible")

# Final static guards.
assert "painterResource" not in read("src/main/java/com/israadev/nuxlauncher/ui/components/GameLoadingOverlay.kt")
assert 'id = "key_w", name = "W"' in read("src/main/java/com/israadev/nuxlauncher/core/controls/ControlLayoutManager.kt")
assert 'id = "key_a", name = "A"' in read("src/main/java/com/israadev/nuxlauncher/core/controls/ControlLayoutManager.kt")
assert "oldJoystickDefaultButtons()" in read("src/main/java/com/israadev/nuxlauncher/core/controls/ControlLayoutManager.kt")
assert '"BL_MENU" ->' in read("src/main/java/com/israadev/nuxlauncher/ui/control/ControlOverlay.kt")
assert "BLClientBMenu(" in read("src/main/java/com/israadev/nuxlauncher/GameActivity.kt")
assert "BLCrosshairPrefs.load(context)" in read("src/main/java/com/israadev/nuxlauncher/GameActivity.kt")
assert "BountyStretchInstaller.prepare(" in read("src/main/java/com/israadev/nuxlauncher/ui/screens/DashboardScreen.kt")
assert "import com.israadev.nuxlauncher.core.settings.BLStretchPrefs" in read("src/main/java/com/israadev/nuxlauncher/ui/screens/DashboardScreen.kt")
print("BL-Client 0.9.6 core patches applied.")
