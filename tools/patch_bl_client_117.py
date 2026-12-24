#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.16: fix navigation placement, About routing, real loading wallpaper and branding."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("1.0.16 required source is missing: " + rel)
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
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)

# A. Render About after the page stack so it is always on top.
dashboard_rel = JAVA + "/ui/screens/DashboardScreen.kt"
dashboard = read(dashboard_rel)
current_tab_anchor = '    var currentTab by remember { mutableStateOf("home") }\n'
if "var showBLQuickAbout by remember { mutableStateOf(false) }" not in dashboard:
    dashboard = once(
        dashboard,
        current_tab_anchor,
        current_tab_anchor + "    var showBLQuickAbout by remember { mutableStateOf(false) }\n",
        "add the global About state"
    )
# Remove the 1.0.15 duplicate that was rendered before the page stack.
dashboard = re.sub(
    r'(?ms)^[ \t]*if \(showBLQuickAbout\) \{\n[ \t]*NuxAboutDialog\(onDismissRequest = \{ showBLQuickAbout = false \}\)\n[ \t]*\}\n\n?',
    "",
    dashboard
)
# Remove any older About renderer, then install one overlay after the final import dialog.
dashboard = re.sub(
    r'(?ms)^[ \t]*if \(showAboutDialog\) \{\n[ \t]*NuxAboutDialog\(\n[ \t]*onDismissRequest = \{ showAboutDialog = false \}\n[ \t]*\)\n[ \t]*\}\n?',
    "",
    dashboard
)
if '"about" -> showBLQuickAbout = true' not in dashboard:
    dashboard = once(
        dashboard,
        '"about" -> currentTab = "settings"',
        '"about" -> showBLQuickAbout = true',
        "route About to the global About page"
    )
pending_block = re.search(
    r'(?ms)^        pendingImport\?\.let \{ importItem ->\n[\s\S]*?^        \}\n',
    dashboard
)
if pending_block is None:
    raise SystemExit("Could not locate the final Dashboard import dialog for the About overlay.")
dashboard = (
    dashboard[:pending_block.end()]
    + "\n        if (showBLQuickAbout) {\n"
    + "            NuxAboutDialog(onDismissRequest = { showBLQuickAbout = false })\n"
    + "        }\n"
    + dashboard[pending_block.end():]
)
if dashboard.count("if (showBLQuickAbout)") != 1:
    raise SystemExit("The About overlay must be rendered exactly once.")
if dashboard.count('"about" -> showBLQuickAbout = true') != 1:
    raise SystemExit("The global About route is not uniquely connected.")

# B. The global hamburger was positioned on top of each section's top-right action buttons.
# Move it left, leaving a clear touch-safe gap for Save/Apply and other page actions.
dashboard, moved_menus = re.subn(
    r'\.padding\(top = 14\.dp, end = 18\.dp\)',
    ".padding(top = 14.dp, end = 76.dp)",
    dashboard
)
if moved_menus < 1:
    raise SystemExit("Could not find the global hamburger placement to move away from toolbar actions.")
write(dashboard_rel, dashboard)

# C. All BOUNTY tabs now use the same animated hamburger from BLLauncherChrome.
# The home no longer contains the old HomeMenuRow AnimatedVisibility block.
home_rel = JAVA + "/ui/screens/BLHomeScene.kt"
home = read(home_rel)
chrome_rel = JAVA + "/ui/screens/BLLauncherChrome.kt"
chrome = read(chrome_rel)
if "BLNavigationMenu(" in home:
    for token in ("AnimatedVisibility(", "fadeIn(", "scaleIn(", "slideInHorizontally("):
        if token not in chrome:
            raise SystemExit("The shared BOUNTY hamburger animation is missing: " + token)
else:
    # Compatibility path for an older home layout which still owns its own menu.
    if "import androidx.compose.animation.scaleIn" not in home:
        home = home.replace(
            "import androidx.compose.animation.slideInVertically\\n",
            "import androidx.compose.animation.slideInVertically\\nimport androidx.compose.animation.scaleIn\\nimport androidx.compose.animation.scaleOut\\n",
            1
        )
    home = once(
        home,
        "enter = fadeIn(tween(160)) + slideInVertically(tween(180)) { -it / 7 },",
        "enter = fadeIn(tween(180)) + scaleIn(tween(210), initialScale = 0.94f) + slideInVertically(tween(210)) { -it / 7 },",
        "animate the home menu opening"
    )
    home = once(
        home,
        "exit = fadeOut(tween(120)) + slideOutVertically(tween(140)) { -it / 9 }",
        "exit = fadeOut(tween(140)) + scaleOut(tween(160), targetScale = 0.97f) + slideOutVertically(tween(160)) { -it / 9 }",
        "animate the home menu closing"
    )
    write(home_rel, home)

# D. Keep imported source images at Full-HD resolution (and up to 2560 px on the long side).
dashboard = read(dashboard_rel)
dashboard = once(
    dashboard,
    "private const val BG_MAX_SIDE = 1600",
    "private const val BG_MAX_SIDE = 2560",
    "preserve Full-HD and higher-resolution wallpapers"
)
write(dashboard_rel, dashboard)

# E. Use Liquid Glass for all shared Amber glass surfaces when settings are applied.
amber_ui_rel = JAVA + "/ui/theme/AmberUi.kt"
amber_ui = read(amber_ui_rel)
# Earlier branding patch pinned AmberStyle.fromId to DEFAULT to disable blur. Restore
# the LIQUID setting globally so every existing amberGlass surface uses the same style.
amber_ui = once(
    amber_ui,
    "fun fromId(id: String?): AmberStyle = DEFAULT",
    "fun fromId(id: String?): AmberStyle = LIQUID",
    "enable Liquid Glass throughout the BOUNTY CLIENT interface"
)
write(amber_ui_rel, amber_ui)

# F. Use the black-and-white Material dark palette already installed by the branding pass.
# If the branding pass has not installed it yet, add it; otherwise leave the palette untouched.
main_rel = JAVA + "/MainActivity.kt"
main = read(main_rel)
if "darkColorScheme(" not in main:
    if "import androidx.compose.material3.darkColorScheme" not in main:
        main = main.replace(
            "import androidx.compose.material3.MaterialTheme\n",
            "import androidx.compose.material3.MaterialTheme\nimport androidx.compose.material3.darkColorScheme\n",
            1
        )
    if "import androidx.compose.ui.graphics.Color" not in main:
        main = main.replace(
            "import androidx.compose.ui.Modifier\n",
            "import androidx.compose.ui.Modifier\nimport androidx.compose.ui.graphics.Color\n",
            1
        )
    main = once(
        main,
        "                    MaterialTheme {",
        """                    MaterialTheme(
                        colorScheme = darkColorScheme(
                            primary = Color.White,
                            onPrimary = Color(0xFF090B0E),
                            secondary = Color(0xFFD6DCE3),
                            onSecondary = Color(0xFF090B0E),
                            tertiary = Color(0xFFB8C0CA),
                            onTertiary = Color(0xFF090B0E),
                            background = Color(0xFF07090D),
                            onBackground = Color.White,
                            surface = Color(0xFF11151B),
                            onSurface = Color.White,
                            surfaceVariant = Color(0xFF202630),
                            onSurfaceVariant = Color(0xFFE6EAF0),
                            outline = Color(0xFF747D88),
                            error = Color(0xFFFF5A60),
                            onError = Color(0xFF090B0E)
                        )
                    ) {""",
        "set global black-and-white button contrast"
    )
write(main_rel, main)
if "darkColorScheme(" not in main:
    raise SystemExit("The BOUNTY CLIENT dark Material color scheme is missing.")

# F. Use the user's exact background selected in the launcher settings for game startup.
# No compiled drawable dependency and no generated/low-resolution substitute image.
loading_rel = JAVA + "/ui/components/GameLoadingOverlay.kt"
loading = r'''package com.israadev.nuxlauncher.ui.components

import android.graphics.BitmapFactory
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Close
import androidx.compose.material3.Icon
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.produceState
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.FilterQuality
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import com.israadev.nuxlauncher.ui.i18n.Tr
import com.israadev.nuxlauncher.ui.components.clickable
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File

/**
 * Full-screen BOUNTY CLIENT game startup screen.
 * It uses the user's own background selected in the launcher settings; no built-in placeholder
 * image and no Android resource lookup. The moving bar is intentionally indeterminate:
 * Minecraft does not expose a reliable startup percentage.
 */
@Suppress("UNUSED_PARAMETER")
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
    val customBackground by produceState<ImageBitmap?>(initialValue = null, key1 = visible) {
        value = withContext(Dispatchers.IO) {
            val file = File(context.filesDir, "home_bg")
            if (!file.isFile || file.length() <= 0L) {
                null
            } else {
                runCatching {
                    BitmapFactory.decodeFile(file.absolutePath)?.asImageBitmap()
                }.getOrNull()
            }
        }
    }

    val movement = rememberInfiniteTransition(label = "bl-game-loading")
    val bandPosition by movement.animateFloat(
        initialValue = -1.1f,
        targetValue = 3.2f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 1650, easing = LinearEasing)
        ),
        label = "bl-game-loading-line"
    )

    Box(
        modifier = modifier
            .fillMaxSize()
            .background(Color(0xFF050609))
    ) {
        customBackground?.let { bitmap ->
            Image(
                bitmap = bitmap,
                contentDescription = null,
                contentScale = ContentScale.Crop,
                filterQuality = FilterQuality.High,
                modifier = Modifier.fillMaxSize()
            )
        }

        // A light scrim keeps the cancel control and progress line readable without hiding the wallpaper.
        Box(
            modifier = Modifier
                .fillMaxSize()
                .background(
                    Brush.verticalGradient(
                        listOf(
                            Color.Black.copy(alpha = 0.22f),
                            Color.Transparent,
                            Color.Black.copy(alpha = 0.42f)
                        )
                    )
                )
        )

        if (showClose) {
            Box(
                modifier = Modifier
                    .align(Alignment.TopEnd)
                    .padding(22.dp)
                    .size(44.dp)
                    .clip(CircleShape)
                    .background(Color.Black.copy(alpha = 0.34f))
                    .border(1.dp, Color.White.copy(alpha = 0.64f), CircleShape)
                    .clickable(onClick = onClose),
                contentAlignment = Alignment.Center
            ) {
                Icon(
                    imageVector = Icons.Outlined.Close,
                    contentDescription = Tr.t("Отменить запуск"),
                    tint = Color.White,
                    modifier = Modifier.size(21.dp)
                )
            }
        }

        // Full-width, animated indeterminate line at the bottom edge.
        Box(
            modifier = Modifier
                .align(Alignment.BottomCenter)
                .fillMaxWidth()
                .padding(start = 24.dp, end = 24.dp, bottom = 25.dp)
                .height(5.dp)
                .clip(CircleShape)
                .background(Color.White.copy(alpha = 0.24f))
        ) {
            Box(
                modifier = Modifier
                    .fillMaxWidth(0.30f)
                    .fillMaxHeight()
                    .graphicsLayer {
                        translationX = size.width * bandPosition
                    }
                    .background(
                        Brush.horizontalGradient(
                            listOf(
                                Color.Transparent,
                                Color.White.copy(alpha = 0.98f),
                                Color.Transparent
                            )
                        )
                    )
            )
        }
    }
}
'''
write(loading_rel, loading)
if "painterResource(" in loading or "R.drawable." in loading:
    raise SystemExit("The game-loading screen still depends on a compiled Android image resource.")
if 'File(context.filesDir, "home_bg")' not in loading or "FilterQuality.High" not in loading:
    raise SystemExit("The custom full-resolution loading wallpaper is not connected.")

# G. Give screen recordings a BOUNTY-owned filename and folder.
record_rel = JAVA + "/core/record/ScreenRecorder.kt"
record = read(record_rel)
# Use the actual filename return statement, regardless of earlier upstream branding edits.
record, file_name_count = re.subn(
    r'(?m)^(\s*return\s+)"[^"]+\.mp4"\s*$',
    r'\1"BL_Client_$stamp.mp4"',
    record,
    count=1
)
if file_name_count == 0 and 'return "BL_Client_$stamp.mp4"' not in record:
    raise SystemExit("Could not locate the recording MP4 output filename.")
record = record.replace("Movies/AmberLauncher", "Movies/BL-Client")
record = record.replace('"/AmberLauncher"', '"/BL-Client"')
record = record.replace('\"AmberLauncher\")', '\"BL-Client\")')
write(record_rel, record)
if 'return "Amber_$stamp.mp4"' in record or "Movies/AmberLauncher" in record or '"/AmberLauncher"' in record:
    raise SystemExit("Old Amber recording output names remain.")

# H. Guard the already-existing custom Minecraft skin picker so it remains wired to the 3D preview.
wardrobe = read(JAVA + "/ui/dialogs/NuxWardrobeDialog.kt")
for token in (
    "rememberLauncherForActivityResult(ActivityResultContracts.GetContent())",
    "SkinUtils.importSkinFromUri(context, account.id, uri)",
    "playerSkin.loadSkin(file, selectedModel)",
    "customSkinPath = skinFile?.absolutePath"
):
    if token not in wardrobe:
        raise SystemExit("Custom Minecraft skin upload path is missing: " + token)

# I. Final integration assertions.
for token in (
    '"about" -> showBLQuickAbout = true',
    ".padding(top = 14.dp, end = 76.dp)",
    "private const val BG_MAX_SIDE = 2560",
):
    joined = "\n".join((dashboard, home))
    if token not in joined:
        raise SystemExit("1.0.16 integration check failed: " + token)
if dashboard.count("if (showBLQuickAbout)") != 1:
    raise SystemExit("The About overlay must be rendered exactly once above the page stack.")
if "painterResource(" in loading:
    raise SystemExit("The crashing painterResource path remains in GameLoadingOverlay.")
if "Amber_$stamp.mp4" in record or "Movies/AmberLauncher" in record:
    raise SystemExit("Old recording branding remains in active output paths.")
print("BOUNTY CLIENT 1.0.16: moved hamburger, smooth home-menu transition, working About route, Liquid Glass default, user-selected full-resolution loading background, safe full-screen animated loading line, and BL-Client recording paths.")
