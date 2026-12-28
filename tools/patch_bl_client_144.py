#!/usr/bin/env python3
"""BL-CLIENT 1.0.41 TEST: repair root Compose theme nesting and add device/cutout adaptation."""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"

# The old 1.0.41 root-theme/layout patch forces opaque black surfaces and restores a
# static wallpaper. The current BOUNTY-owned HomeScene is already a transparent glass
# layout; 1.1.0's final patch now owns the global translucent Material theme, shared
# video background, and BL-Menu surfaces. Do not let this legacy patch overwrite them.
legacy_home = ROOT / "BL-CLIENT-ANDROID/BLHomeScene.kt"
if legacy_home.is_file():
    legacy_source = legacy_home.read_text(encoding="utf-8")
    if "BoxWithConstraints(modifier.fillMaxSize())" in legacy_source and "BLNavigationMenu(" in legacy_source:
        # Keep the poster drawable available for the video player's first frame/fallback.
        # This is not drawn as a persistent wallpaper; the shared MP4 remains the real background.
        background_source = ROOT / "BL-CLIENT-ANDROID/assets/bl_home_background.webp"
        background_target = APP / "src/main/res/drawable-nodpi/bl_home_background.webp"
        if not background_source.is_file():
            raise SystemExit("Required BOUNTY startup poster asset is missing.")
        background_target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(background_source, background_target)
        print("BOUNTY 1.1.0 startup poster retained; legacy opaque black theme/static wallpaper patch skipped.")
        raise SystemExit(0)

def app_read(rel):
    p = JAVA / rel
    if not p.is_file():
        raise SystemExit("Required Android source missing: " + str(p))
    return p.read_text(encoding="utf-8")

def app_write(rel, data):
    p = JAVA / rel
    p.write_text(data, encoding="utf-8")

def add_import(source, line, anchor):
    if line not in source:
        if anchor not in source:
            raise SystemExit("Import anchor not found: " + anchor)
        source = source.replace(anchor, anchor + "\n" + line, 1)
    return source

# A. Rebuild setContent from a stable semantic boundary. The 1.0.41.0 patch
# matched nested braces inside Compose lambdas and generated an invalid Kotlin tree.
main = app_read("MainActivity.kt")
body_start_anchor = "                            var introDone by remember { mutableStateOf(!showStorageIntro) }"
body_end_anchor = "                            AmberWhatsNewPrompt(enabled = introDone && migrationIdle && !updateOpen && welcomeDone)"
if body_start_anchor not in main or body_end_anchor not in main:
    raise SystemExit("MainActivity content body markers are missing; refusing to overwrite the screen flow.")
body_start = main.index(body_start_anchor)
body_end = main.index(body_end_anchor, body_start) + len(body_end_anchor)
body = main[body_start:body_end]
set_start = main.find("        setContent {")
cold_start = main.find("        // Catatan waktu start dingin:", body_end)
if set_start < 0 or cold_start < 0:
    raise SystemExit("MainActivity setContent block boundaries were not found.")

for line, anchor in (
    ("import androidx.compose.foundation.layout.WindowInsets", "import androidx.compose.foundation.layout.fillMaxSize"),
    ("import androidx.compose.foundation.layout.displayCutout", "import androidx.compose.foundation.layout.WindowInsets"),
    ("import androidx.compose.foundation.layout.windowInsetsPadding", "import androidx.compose.foundation.layout.displayCutout"),
    ("import com.israadev.nuxlauncher.ui.screens.BLAccountTheme", "import com.israadev.nuxlauncher.ui.screens.DashboardScreen")
):
    main = add_import(main, line, anchor)

# Import insertion changes every later character offset. Recalculate both splice
# boundaries after imports; using the pre-import offsets cuts the Kotlin class body.
set_start = main.find("        setContent {")
cold_start = main.find("        // Catatan waktu start dingin:")
if set_start < 0 or cold_start < 0 or cold_start <= set_start:
    raise SystemExit("MainActivity splice boundaries became invalid after imports.")

new_set_content = """        setContent {
            AmberLanguageHost {
                NuxResponsiveTheme {
                    BLAccountTheme {
                        MaterialTheme(
                            colorScheme = androidx.compose.material3.darkColorScheme(
                                primary = androidx.compose.ui.graphics.Color.White,
                                onPrimary = androidx.compose.ui.graphics.Color(0xFF050505),
                                secondary = androidx.compose.ui.graphics.Color.White,
                                onSecondary = androidx.compose.ui.graphics.Color(0xFF050505),
                                background = androidx.compose.ui.graphics.Color(0xFF050505),
                                onBackground = androidx.compose.ui.graphics.Color.White,
                                surface = androidx.compose.ui.graphics.Color(0xFF141414),
                                onSurface = androidx.compose.ui.graphics.Color.White,
                                surfaceVariant = androidx.compose.ui.graphics.Color(0xFF292929),
                                onSurfaceVariant = androidx.compose.ui.graphics.Color(0xFFBDBDBD),
                                outline = androidx.compose.ui.graphics.Color(0xFFBDBDBD),
                                error = androidx.compose.ui.graphics.Color(0xFFBDBDBD),
                                onError = androidx.compose.ui.graphics.Color(0xFF050505)
                            )
                        ) {
                            com.israadev.nuxlauncher.ui.components.GamepadFocusProvider {
                                com.israadev.nuxlauncher.ui.components.LauncherPointerHost {
                                    Surface(
                                        modifier = Modifier
                                            .fillMaxSize()
                                            .windowInsetsPadding(WindowInsets.displayCutout)
                                            .launcherPointer(),
                                        color = NuxColors.Background
                                    ) {
""" + body + """
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }

"""
main = main[:set_start] + new_set_content + main[cold_start:]
if "setContent {" not in main or "override fun onResume()" not in main:
    raise SystemExit("MainActivity rebuild lost its Activity lifecycle methods.")
if main.count("setContent {") != 1:
    raise SystemExit("MainActivity must contain exactly one setContent call.")

# Android 9+ must not draw app controls in the camera cutout area. Insets are
# still consumed by Compose for dialog windows and devices with edge-to-edge.
old = "params.layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES"
new = "params.layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_NEVER"
if old in main:
    main = main.replace(old, new, 1)
elif new not in main:
    raise SystemExit("Display cutout window policy anchor missing.")
app_write("MainActivity.kt", main)

# B. Make scaling classify a tablet from its usable short side, not height alone.
responsive = app_read("ui/theme/NuxResponsive.kt")
responsive = responsive.replace(
    "val isTablet = screenHeightDp >= 520.dp || configuration.smallestScreenWidthDp >= 600\n    val isCompact = screenHeightDp < 350.dp",
    """val shortSideDp = min(screenWidthDp.value, screenHeightDp.value).dp
    val longSideDp = max(screenWidthDp.value, screenHeightDp.value).dp
    // A wide landscape phone must remain a phone; folded/unfolded tablets are detected by
    // Android's smallestWidthDp or by a genuinely tablet-sized window in both dimensions.
    val isTablet = configuration.smallestScreenWidthDp >= 600 ||
        (longSideDp >= 960.dp && shortSideDp >= 600.dp)
    val isCompact = shortSideDp < 350.dp"""
)
if "val shortSideDp" not in responsive or "val longSideDp" not in responsive:
    raise SystemExit("NuxResponsive device classification patch did not apply.")
app_write("ui/theme/NuxResponsive.kt", responsive)

# C. Apply the camera-safe cutout insets inside all Compose glass dialogs too.
components = app_read("ui/components/NuxComponents.kt")
dialog_start = components.find("fun NuxDialog(")
if dialog_start < 0:
    raise SystemExit("NuxDialog function was not found.")
box_anchor = """.fillMaxSize()
                    .launcherPointer()"""
if box_anchor in components[dialog_start:]:
    components = components[:dialog_start] + components[dialog_start:].replace(
        box_anchor,
        """.fillMaxSize()
                    .windowInsetsPadding(WindowInsets.displayCutout)
                    .launcherPointer()""",
        1
    )
elif ".windowInsetsPadding(WindowInsets.displayCutout)" not in components[dialog_start:]:
    raise SystemExit("NuxDialog cutout-safe container anchor missing.")
app_write("ui/components/NuxComponents.kt", components)

# D. Make the BOUNTY home layout actually use its existing camera side-insets.
# It remains landscape-first; compact phones and very large tablets get separate
# proportions and capped content widths instead of overflowing fixed fractions.
home_path = ROOT / "BL-CLIENT-ANDROID/BLHomeScene.kt"
home_app = JAVA / "ui/screens/BLHomeScene.kt"
if not home_path.is_file():
    raise SystemExit("Product-owned BLHomeScene.kt is missing.")
home = home_path.read_text(encoding="utf-8")
if "import com.israadev.nuxlauncher.ui.theme.LocalNuxScale" not in home:
    home = home.replace(
        "import com.israadev.nuxlauncher.core.skin.SkinUtils\n",
        "import com.israadev.nuxlauncher.core.skin.SkinUtils\nimport com.israadev.nuxlauncher.ui.theme.LocalNuxScale\n",
        1
    )
home = home.replace(
    """    @Suppress("UNUSED_VARIABLE")
    val compatibility = listOf(showSkin, skinScale, rendererLabel, isReady, onOpenHelp, onEditInstance, startInset, endInset)""",
    """    @Suppress("UNUSED_VARIABLE")
    val compatibility = listOf(showSkin, skinScale, rendererLabel, isReady, onOpenHelp, onEditInstance)"""
)
home = home.replace(
    """    BoxWithConstraints(modifier.fillMaxSize().background(Color.Black)) {
        // Фон занимает весь экран; мягкое затемнение оставляет изображение заметным и""",
    """    BoxWithConstraints(modifier.fillMaxSize().background(Color.Black)) {
        val uiScale = LocalNuxScale.current.scaleFactor.coerceAtLeast(0.5f)
        // maxWidth/maxHeight already use the app's adaptive density; divide by that scale
        // to classify the real available landscape window in dp (including split-screen).
        val designWidthDp = maxWidth.value / uiScale
        val designHeightDp = maxHeight.value / uiScale
        val compactLandscape = designWidthDp < 760f || designHeightDp < 360f
        val tabletLandscape = designWidthDp >= 1000f && designHeightDp >= 560f
        val versionListMaxHeight = (maxHeight * (if (compactLandscape) 0.27f else 0.34f))
            .coerceIn(if (compactLandscape) 82.dp else 110.dp, if (compactLandscape) 132.dp else 174.dp)
        val safeStart = startInset.coerceAtLeast(0.dp)
        val safeEnd = endInset.coerceAtLeast(0.dp)
        val topPanelWidth = if (compactLandscape) 0.58f else 0.52f
        val actionWidth = if (compactLandscape) 0.64f else 0.54f
        // Фон занимает весь экран; мягкое затемнение оставляет изображение заметным и"""
)
home = home.replace(
    """.align(Alignment.TopEnd)
                .padding(top = 70.dp, end = 20.dp)
                .fillMaxWidth(0.52f)
                .widthIn(max = 455.dp),""",
    """.align(Alignment.TopEnd)
                .padding(
                    top = if (compactLandscape) 42.dp else if (tabletLandscape) 74.dp else 70.dp,
                    end = safeEnd + if (compactLandscape) 12.dp else 20.dp
                )
                .fillMaxWidth(topPanelWidth)
                .widthIn(max = if (tabletLandscape) 520.dp else 455.dp),"""
)
home = home.replace(
    """.heightIn(min = 84.dp, max = (maxHeight * 0.34f).coerceIn(110.dp, 174.dp)),""",
    """.heightIn(min = 72.dp, max = versionListMaxHeight),"""
)
home = home.replace(
    """modifier = Modifier.align(Alignment.TopEnd).padding(top = 14.dp, end = 18.dp).zIndex(12f),""",
    """modifier = Modifier.align(Alignment.TopEnd)
                .padding(
                    top = if (compactLandscape) 7.dp else 14.dp,
                    end = safeEnd + if (compactLandscape) 10.dp else 18.dp
                ).zIndex(12f),"""
)
home = home.replace(
    """.fillMaxWidth(0.54f)
                .padding(start = 20.dp, bottom = 19.dp)""",
    """.fillMaxWidth(actionWidth)
                .widthIn(max = if (tabletLandscape) 640.dp else 570.dp)
                .padding(
                    start = safeStart + if (compactLandscape) 12.dp else 20.dp,
                    bottom = if (compactLandscape) 9.dp else 19.dp
                )"""
)
if "val compactLandscape" not in home or "safeStart + if (compactLandscape)" not in home:
    raise SystemExit("Responsive/cutout-safe home layout did not apply.")
# Make the product-owned home wallpaper available as an Android drawable resource.
background_source = ROOT / "BL-CLIENT-ANDROID/assets/bl_home_background.webp"
background_target = APP / "src/main/res/drawable-nodpi/bl_home_background.webp"
if not background_source.is_file():
    raise SystemExit("BOUNTY home background asset is missing.")
background_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(background_source, background_target)

home = home.replace(
    """        val homeBackgroundPainter = try {
            painterResource(com.israadev.nuxlauncher.R.drawable.bl_home_background)
        } catch (error: Exception) {
            android.util.Log.e("BL-CLIENT", "Не удалось загрузить фон главного экрана", error)
            null
        }
        if (homeBackgroundPainter != null) {
            Image(
                painter = homeBackgroundPainter,
                contentDescription = "Фон BOUNTY CLIENT",
                contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxSize()
            )
        } else {
            // Безопасная подложка вместо аварийного завершения приложения.
            Box(Modifier.fillMaxSize().background(Color(0xFF080A0E)))
        }""",
    """        Image(
            painter = painterResource(com.israadev.nuxlauncher.R.drawable.bl_home_background),
            contentDescription = "Фон BOUNTY CLIENT",
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize()
        )""",
    1
)
home = home.replace(
    """.background(
                    if (primary) Color.White
                    else Brush.verticalGradient(
                        listOf(Color.White.copy(alpha = 0.17f), Color.White.copy(alpha = 0.045f))
                    )
                )""",
    """.background(
                    Brush.verticalGradient(
                        if (primary) listOf(Color.White, Color.White)
                        else listOf(Color.White.copy(alpha = 0.17f), Color.White.copy(alpha = 0.045f))
                    )
                )""",
    1
)
if "val versionListMaxHeight" not in home or "max = versionListMaxHeight" not in home:
    raise SystemExit("Adaptive version-list height patch did not apply.")
if "homeBackgroundPainter = try" in home:
    raise SystemExit("Compose painterResource try/catch removal failed.")
if "Brush.verticalGradient(\n                        if (primary)" not in home:
    raise SystemExit("Home glass button brush type patch did not apply.")

home_path.write_text(home, encoding="utf-8")
home_app.write_text(home, encoding="utf-8")

# E. Keep dialogs comfortably bounded on tablet-size windows and avoid the camera.
components = app_read("ui/components/NuxComponents.kt")
components = components.replace(
    "dialogModifier.fillMaxWidth(defaultWidthFraction).fillMaxHeight(0.96f)",
    "dialogModifier.fillMaxWidth(defaultWidthFraction).widthIn(max = if (isTablet) 780.dp else 640.dp).fillMaxHeight(0.96f)"
)
components = components.replace(
    "dialogModifier.fillMaxWidth(defaultWidthFraction).wrapContentHeight()",
    "dialogModifier.fillMaxWidth(defaultWidthFraction).widthIn(max = if (isTablet) 780.dp else 640.dp).wrapContentHeight()"
)
app_write("ui/components/NuxComponents.kt", components)

# F. Structural checks: balanced root wrappers by explicit markers, no old short-edge mode,
# camera-safe modifiers in root and dialogs, and responsive screen constraints.
main_check = app_read("MainActivity.kt")
if main_check.count("setContent {") != 1 or "BLAccountTheme {" not in main_check:
    raise SystemExit("MainActivity root theme structure validation failed.")
if "fillMaxSizeimport" in main_check or "DashboardScreenimport" in main_check:
    raise SystemExit("MainActivity import line-boundary validation failed.")
if "LAYOUT_IN_DISPLAY_CUTOUT_MODE_NEVER" not in main_check or "WindowInsets.displayCutout" not in main_check:
    raise SystemExit("Android camera cutout safety validation failed.")
if ".windowInsetsPadding(WindowInsets.displayCutout)" not in app_read("ui/components/NuxComponents.kt"):
    raise SystemExit("Compose dialog camera-safe padding validation failed.")
if "tabletLandscape" not in home_path.read_text(encoding="utf-8"):
    raise SystemExit("Tablet layout validation failed.")
if "shortSideDp" not in app_read("ui/theme/NuxResponsive.kt"):
    raise SystemExit("Adaptive screen-size metrics validation failed.")

print("BL-CLIENT 1.0.41: repaired MainActivity theme nesting; added landscape phone/tablet layout breakpoints, max-widths, scale-aware compact spacing, Android NEVER-cutout window policy, and camera-safe insets for app/dialog surfaces.")
