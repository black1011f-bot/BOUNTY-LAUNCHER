#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0: final dark Liquid Glass, exact user assets and UI repair."""
from __future__ import annotations

import base64
import io
import re
import runpy
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
RES = APP / "src/main/res"
ASSET_DIR = ROOT / "BL-CLIENT-ANDROID/assets"
ASSET_FILES = {
    "launcher_icon.webp": ASSET_DIR / "user_launcher_icon.webp.b64",
    "background_primary.webp": ASSET_DIR / "user_background_primary.webp.b64",
    "background_secondary.webp": ASSET_DIR / "user_background_secondary.webp.b64",
}


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"Required source is missing: {path.relative_to(ROOT)}")
    return path.read_text(encoding="utf-8")


def add_import(path: Path, package: str) -> None:
    source = require(path)
    line = "import " + package
    if line not in source:
        first = source.find("\n")
        if first < 0:
            raise SystemExit(f"Cannot add import to invalid Kotlin file: {path}")
        source = source[:first + 1] + "\n" + line + "\n" + source[first + 1:]
        path.write_text(source, encoding="utf-8")


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected one anchor, found {count}")
    return source.replace(old, new, 1)


def install_user_assets() -> None:
    try:
        missing = [str(path.relative_to(ROOT)) for path in ASSET_FILES.values() if not path.is_file()]
        if missing:
            raise FileNotFoundError("missing user asset sources: " + ", ".join(missing))
        assets = {
            name: base64.b64decode(path.read_text(encoding="ascii").strip(), validate=True)
            for name, path in ASSET_FILES.items()
        }
        for name, raw in assets.items():
            with Image.open(io.BytesIO(raw)) as im:
                im.load()
                if im.format != "WEBP":
                    raise ValueError(f"{name} must be a WebP image")
                if name == "launcher_icon.webp" and (im.width != im.height or im.width < 256):
                    raise ValueError(f"Launcher icon must be square and >=256px, got {im.size}")
                if name.startswith("background_") and (im.width < 600 or im.height < 300):
                    raise ValueError(f"Background is too small: {name} {im.size}")
    except Exception as exc:
        raise SystemExit(f"Cannot validate the exact user-provided artwork: {exc}") from exc

    icon = assets["launcher_icon.webp"]
    icon_b64 = ASSET_DIR / "bounty_launcher_icon_arm64.webp.b64"
    icon_b64.write_text(base64.b64encode(icon).decode("ascii") + "\n", encoding="ascii")

    drawable = RES / "drawable-nodpi"
    drawable.mkdir(parents=True, exist_ok=True)
    (drawable / "bounty_background_primary.webp").write_bytes(assets["background_primary.webp"])
    (drawable / "bounty_background_secondary.webp").write_bytes(assets["background_secondary.webp"])
    # The legacy loading-background resource is kept, but the current user wallpaper becomes
    # the packaged Home poster as well; this prevents the old generated image replacing it.
    (drawable / "bl_home_background.webp").write_bytes(assets["background_primary.webp"])

    manifest = APP / "src/main/AndroidManifest.xml"
    m = require(manifest)
    m = m.replace("@mipmap/ic_launcher_round", "@mipmap/bl_client_launcher_icon")
    m = m.replace("@mipmap/ic_launcher", "@mipmap/bl_client_launcher_icon")
    manifest.write_text(m, encoding="utf-8")

    old_argv = sys.argv[:]
    try:
        sys.argv = [str(ROOT / "tools/apply_bounty_icon.py"), "arm64"]
        runpy.run_path(str(ROOT / "tools/apply_bounty_icon.py"), run_name="__main__")
    finally:
        sys.argv = old_argv

    for name in ("bounty_background_primary.webp", "bounty_background_secondary.webp", "bl_home_background.webp"):
        target = drawable / name
        if not target.is_file() or target.stat().st_size == 0:
            raise SystemExit(f"User background was not copied into Android resources: {name}")
    print("Installed both user-provided BOUNTY wallpapers and the exact user app icon (ARM64).")


# Required: actually install the validated user-provided assets before any later guard/build step.
install_user_assets()


# 1. Restore the original dark text/surface mapping accidentally inverted by patch 1.1.0.
# The shared AmberGlass material then applies real backdrop blur, rather than opaque white cards.
LIGHT_TO_ORIGINAL = {
    "Color(0xDCEEF3F8)": "Color(0xB04D637D)",
    "Color(0xBFFFFFFF)": "Color(0x884D6783)",
    "Color(0xC7FFFFFF)": "Color(0x994D6783)",
    "Color(0xDDEEF3F8)": "Color(0xA64F647D)",
    "Color(0xB8FFFFFF)": "Color(0x884F647D)",
    "Color(0x9FFFFFFF)": "Color(0x664F647D)",
    "Color(0xDDE3EAF1)": "Color(0xAA6D8AA8)",
    "Color(0xDDE5EBF1)": "Color(0xA66D8AA8)",
    "Color(0xE8F7F9FC)": "Color(0xB85B7897)",
    "Color(0xDDF7F9FC)": "Color(0x885B7897)",
    "Color(0xAFFFFFFF)": "Color(0x66485E77)",
    "Color(0xA8E8EEF4)": "Color(0x66475F78)",
    "Color(0xFFE0E7EE)": "Color(0xFF536B86)",
    "Color(0xDDF2F5F8)": "Color(0xA64A6078)",
    "Color(0xB8E7EDF3)": "Color(0x6B6A88A8)",
    "Color(0xFF687583)": "Color(0xFFADB6C1)",
    "Color(0xFF35414D)": "Color(0xFFE0E4E9)",
    "Color(0xFF17212B)": "Color(0xFFF4F6F8)",
    "Color(0xFF26323E)": "Color(0xFFE5EDF5)",
    "Color(0xFFF6F8FA)": "Color(0xFF07090C)",
    "Color(0xFFF5F7FA)": "Color(0xFF08090B)",
    "Color(0xDCEEF3F8)": "Color(0xB04D637D)",
    "Color(0x557A8794)": "Color(0xFF303640)",
    "Color(0x667A8794)": "Color(0xFF303741)",
    "Color(0x668A98A6)": "Color(0xFF39414B)",
    "Color(0xFFF4F7FA)": "Color(0xFF0F1115)",
}

for path in JAVA.rglob("*.kt"):
    source = path.read_text(encoding="utf-8")
    before = source
    for light, original in LIGHT_TO_ORIGINAL.items():
        source = source.replace(light, original)
    source = source.replace("color = Color(0xFF263440).copy", "color = Color.White.copy")
    source = source.replace("tint = Color(0xFF263440).copy", "tint = Color.White.copy")
    source = source.replace("val ButtonText = Color(0xFF17212B)", "val ButtonText = Color.White")
    source = source.replace("color = Color(0xFF1B2732)", "color = Color.White")
    source = source.replace("tint = Color(0xFF263440)", "tint = Color.White")
    source = source.replace("contentColor = Color(0xFF1B2732)", "contentColor = Color.White")
    if source != before:
        path.write_text(source, encoding="utf-8")

main = JAVA / "MainActivity.kt"
if main.is_file():
    s = main.read_text(encoding="utf-8")
    s = s.replace("lightColorScheme(", "darkColorScheme(").replace("lightColorScheme", "darkColorScheme")
    s = s.replace("background = Color(0xFFF4F7FA)", "background = Color.Transparent")
    s = s.replace("onBackground = Color(0xFF1B2732)", "onBackground = Color.White")
    s = s.replace("onSurface = Color(0xFF1B2732)", "onSurface = Color.White")
    s = s.replace("onPrimary = Color(0xFF17212B)", "onPrimary = Color.White")
    s = s.replace("onSecondary = Color(0xFF263440)", "onSecondary = Color.White")
    s = s.replace("onPrimaryContainer = Color(0xFF17212B)", "onPrimaryContainer = Color.White")
    s = s.replace("onSecondaryContainer = Color(0xFF263440)", "onSecondaryContainer = Color.White")
    if "import androidx.compose.material3.darkColorScheme" not in s:
        i = s.find("\n")
        s = s[:i + 1] + "\nimport androidx.compose.material3.darkColorScheme\n" + s[i + 1:]
    main.write_text(s, encoding="utf-8")

for path in (APP / "src/main/res/values/themes.xml", APP / "src/main/res/values/styles.xml"):
    if path.is_file():
        s = path.read_text(encoding="utf-8")
        s = s.replace("#F5F7FA", "#08090B").replace("#F4F7FA", "#080A0D")
        path.write_text(s, encoding="utf-8")

# 2. Make Liquid Glass the actual default style. On Android 12+ the shared backdrop is blurred
# once in DashboardScreen and reused by every amberGlass surface.
amber_ui = JAVA / "ui/theme/AmberUi.kt"
a = require(amber_ui)
a = replace_once(a, "setStyle(s.uiStyle)", 'setStyle("liquid")', "force Liquid Glass as the client style")
amber_ui.write_text(a, encoding="utf-8")

amber_glass = JAVA / "ui/theme/AmberGlass.kt"
g = require(amber_glass)
g = g.replace(
    "val baseShade = if (kind == AmberGlassKind.Home) 0.40f else 0.18f + 0.42f * AmberUi.dim",
    "val baseShade = if (kind == AmberGlassKind.Home) 0.28f else 0.08f + 0.24f * AmberUi.dim"
)
g = g.replace(
    "0f to Color.White.copy(alpha = 0.16f),\n            0.5f to Color.White.copy(alpha = 0.03f)",
    "0f to Color.White.copy(alpha = 0.12f),\n            0.5f to Color.White.copy(alpha = 0.025f)"
)
amber_glass.write_text(g, encoding="utf-8")

# 3. The common BOUNTY glass modifier now uses the real shared blurred backdrop and a moving
# cool-silver/cyan reflection. It is intentionally not a solid white fill.
design = JAVA / "ui/screens/BLDesignSystem.kt"
d = require(design)
for package in (
    "androidx.compose.animation.core.LinearEasing",
    "androidx.compose.animation.core.RepeatMode",
    "androidx.compose.animation.core.animateFloat",
    "androidx.compose.animation.core.infiniteRepeatable",
    "androidx.compose.animation.core.rememberInfiniteTransition",
    "androidx.compose.animation.core.tween",
    "androidx.compose.runtime.getValue",
    "androidx.compose.ui.draw.drawWithContent",
    "androidx.compose.ui.draw.shadow",
    "androidx.compose.ui.geometry.Offset",
    "com.israadev.nuxlauncher.ui.theme.AmberGlassKind",
    "com.israadev.nuxlauncher.ui.theme.amberGlass",
):
    line = "import " + package
    if line not in d:
        first = d.find("\n")
        d = d[:first + 1] + "\n" + line + "\n" + d[first + 1:]

glass_start = d.find("@Composable\nfun Modifier.blLiquidGlass(")
if glass_start < 0:
    glass_start = d.find("fun Modifier.blLiquidGlass(")
glass_end = d.find("@Composable\nfun BLBrandFont", glass_start)
if glass_start < 0 or glass_end < 0:
    raise SystemExit("Could not locate shared BOUNTY glass material.")
new_glass = """@Composable
fun Modifier.blLiquidGlass(shape: Shape, selected: Boolean = false): Modifier {
    val transition = rememberInfiniteTransition(label = "bounty-liquid-glass")
    val reflection by transition.animateFloat(
        initialValue = -0.35f,
        targetValue = 1.35f,
        animationSpec = infiniteRepeatable(
            animation = tween(6200, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "bounty-liquid-glass-reflection"
    )
    return this
        .shadow(if (selected) 17.dp else 11.dp, shape, clip = false)
        .amberGlass(shape, AmberGlassKind.Panel)
        .clip(shape)
        .drawWithContent {
            drawContent()
            val x = size.width * reflection
            drawRect(
                brush = Brush.linearGradient(
                    colors = listOf(
                        Color.Transparent,
                        Color.White.copy(alpha = 0.025f),
                        Color(0xFF9BDFFF).copy(alpha = 0.085f),
                        Color.White.copy(alpha = 0.035f),
                        Color.Transparent
                    ),
                    start = Offset(x - size.width * 0.32f, 0f),
                    end = Offset(x + size.width * 0.32f, size.height)
                )
            )
        }
        .border(
            0.9.dp,
            Brush.linearGradient(
                listOf(
                    Color.White.copy(alpha = if (selected) 0.38f else 0.25f),
                    Color(0xFF9BDFFF).copy(alpha = 0.12f),
                    Color.White.copy(alpha = 0.19f)
                )
            ),
            shape
        )
}

"""
d = d[:glass_start] + new_glass + d[glass_end:]
design.write_text(d, encoding="utf-8")

# Compact glass section headings so the banner does not consume half the viewport.
d = require(design)
d = d.replace(".padding(15.dp),\n        verticalArrangement = Arrangement.spacedBy(5.dp)", ".padding(horizontal = 12.dp, vertical = 9.dp),\n        verticalArrangement = Arrangement.spacedBy(3.dp)")
d = d.replace('fontSize = 20.sp,\n            lineHeight = 24.sp', 'fontSize = 18.sp,\n            lineHeight = 21.sp')
d = d.replace('fontSize = 12.sp,\n            lineHeight = 17.sp', 'fontSize = 11.sp,\n            lineHeight = 14.sp')
design.write_text(d, encoding="utf-8")

# 4. Make the user's first image the shared launcher wallpaper. The existing pinned
# DashboardScreen already feeds this bundled poster through HomeBackground on every tab.
dashboard = JAVA / "ui/screens/DashboardScreen.kt"
s = require(dashboard)
home_start = s.find("private fun HomeStillBackground(")
home_end = s.find("/** Dialog kecil:", home_start)
if home_start < 0 or home_end < 0:
    raise SystemExit("Could not isolate HomeStillBackground.")
home = s[home_start:home_end].replace(
    "painterResource(id = R.drawable.mc_hero_bg)",
    "painterResource(id = R.drawable.bounty_background_primary)"
)
if "R.drawable.bounty_background_primary" not in home:
    raise SystemExit("The user's primary BOUNTY wallpaper is not used by HomeStillBackground.")
s = s[:home_start] + home + s[home_end:]
dashboard.write_text(s, encoding="utf-8")

# 5. Use the user's second photograph as the dedicated Minecraft Versions backdrop,
# behind the dark glass panel. Keep its title, filters and list in their scroll container.
versions = JAVA / "ui/screens/BLVersionsScreen.kt"
v = require(versions)
for package in (
    "androidx.compose.foundation.Image",
    "androidx.compose.ui.res.painterResource",
    "androidx.compose.ui.layout.ContentScale",
):
    add_import(versions, package)
v = require(versions)
# patch_bl_client_160 already removes the animated winter placeholder and leaves
# a comment in its place. Replace either that marker or the original call exactly once.
background_markers = (
    "        // Shared BOUNTY anime video is the only full-screen background.",
    "        BLWinterVersionsBackground(Modifier.fillMaxSize())",
)
background_replacement = """        Image(
            painter = painterResource(id = R.drawable.bounty_background_secondary),
            contentDescription = null,
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize()
        )"""
if "R.drawable.bounty_background_secondary" not in v:
    found = [marker for marker in background_markers if marker in v]
    if len(found) == 1:
        v = v.replace(found[0], background_replacement, 1)
    else:
        # Current BOUNTY Versions has a direct root Box rather than the old winter
        # placeholder. Let the stable root-container fallback below install the image.
        print("Versions backdrop: legacy 1.1.0 marker absent; using root Box fallback.")

if "R.drawable.bounty_background_secondary" not in v:
    # patch_bl_client_160 variants may have changed the placeholder text. As a final
    # stable fallback, add the user's image as the first child of the Versions root Box.
    root_box = "    Box(modifier = modifier.fillMaxSize()) {"
    root_image = """        Image(
            painter = painterResource(id = R.drawable.bounty_background_secondary),
            contentDescription = null,
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize()
        )
"""
    if root_box not in v:
        raise SystemExit("Cannot find the Versions root Box to attach the secondary user wallpaper.")
    v = v.replace(root_box, root_box + "\\n" + root_image, 1)
if "R.drawable.bounty_background_secondary" not in v:
    raise SystemExit("The second user-provided wallpaper is not connected to the Versions screen.")
add_import(versions, "com.israadev.nuxlauncher.R")

for package in (
    "androidx.compose.animation.AnimatedVisibility",
    "androidx.compose.animation.fadeIn",
    "androidx.compose.animation.fadeOut",
    "androidx.compose.animation.slideInVertically",
    "androidx.compose.animation.slideOutVertically",
    "androidx.compose.runtime.snapshotFlow",
    "androidx.compose.ui.zIndex",
    "kotlinx.coroutines.flow.collect",
):
    add_import(versions, package)
v = require(versions)

state_anchor = """    var installFilter by remember { mutableStateOf(BLVInstallFilter.ALL) }

    val selected = instances.firstOrNull { it.id == selectedId }"""
state_new = """    var installFilter by remember { mutableStateOf(BLVInstallFilter.ALL) }
    val pageScrollState = rememberScrollState()
    var compactHeaderVisible by remember { mutableStateOf(false) }
    LaunchedEffect(pageScrollState) {
        var previous = 0
        snapshotFlow { pageScrollState.value }.collect { current ->
            compactHeaderVisible = current > 110 && current < previous
            previous = current
        }
    }

    val selected = instances.firstOrNull { it.id == selectedId }"""
if state_anchor in v:
    v = v.replace(state_anchor, state_new, 1)
elif "compactHeaderVisible" not in v:
    raise SystemExit("Cannot locate Versions filter state to add scroll-direction tracking.")

if ".verticalScroll(pageScrollState)" not in v:
    if ".verticalScroll(rememberScrollState())" in v:
        v = v.replace(".verticalScroll(rememberScrollState())", ".verticalScroll(pageScrollState)", 1)
    else:
        outer = """            modifier = Modifier.fillMaxSize()
                .padding(start = 15.dp, end = 15.dp, top = 13.dp, bottom = 8.dp),"""
        outer_new = """            modifier = Modifier.fillMaxSize()
                .verticalScroll(pageScrollState)
                .padding(start = 15.dp, end = 15.dp, top = 13.dp, bottom = 8.dp),"""
        v = replace_once(v, outer, outer_new, "make Versions header and filters scroll with content")
if ".verticalScroll(pageScrollState)" not in v:
    raise SystemExit("Versions page did not adopt the shared scroll state.")

page_start = v.find("fun BLVersionsPage(")
page_end = v.find("@Composable\nprivate fun BLVSelectedVersionCard", page_start)
if page_start < 0 or page_end < 0:
    raise SystemExit("Cannot isolate BLVersionsPage for compact header.")
close = v.rfind("\n    }\n}", page_start, page_end)
if close < 0:
    raise SystemExit("Cannot locate Versions root Box close for compact header.")
if "compactHeaderVisible" not in v[close:page_end]:
    compact_header = """        AnimatedVisibility(
            visible = compactHeaderVisible,
            modifier = Modifier.align(Alignment.TopCenter).zIndex(6f),
            enter = fadeIn(tween(160)) + slideInVertically(tween(190)) { -it / 2 },
            exit = fadeOut(tween(120)) + slideOutVertically(tween(140)) { -it / 2 }
        ) {
            Row(
                modifier = Modifier.fillMaxWidth()
                    .padding(start = 15.dp, end = 15.dp, top = 7.dp)
                    .blLiquidGlass(RoundedCornerShape(14.dp))
                    .padding(horizontal = 12.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text("Версии Minecraft", color = BLVText, fontSize = 12.sp,
                    fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
                Surface(
                    color = BLVAccent, shape = RoundedCornerShape(9.dp),
                    modifier = Modifier.height(32.dp).clickable(onClick = onCreate)
                ) {
                    Row(
                        Modifier.padding(horizontal = 10.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(4.dp)
                    ) {
                        Icon(Icons.Outlined.Add, contentDescription = null, tint = BLVText, modifier = Modifier.size(15.dp))
                        Text("НОВАЯ", color = BLVText, fontSize = 9.sp, fontWeight = FontWeight.ExtraBold)
                    }
                }
            }
        }
"""
    v = v[:close] + "\n" + compact_header + v[close:]
versions.write_text(v, encoding="utf-8")

# 6. Rework the in-game BL-Menu without removing its legacy actions/settings wiring.

# 6. Rework the in-game BL-Menu without removing its legacy actions/settings wiring.
menu = JAVA / "BLClientBMenu.kt"
b = require(menu)
for package in (
    "androidx.compose.animation.AnimatedVisibility",
    "androidx.compose.animation.fadeIn",
    "androidx.compose.animation.fadeOut",
    "androidx.compose.animation.scaleIn",
    "androidx.compose.animation.scaleOut",
    "androidx.compose.animation.slideInHorizontally",
    "androidx.compose.animation.slideOutHorizontally",
    "androidx.compose.ui.draw.scale",
    "android.graphics.drawable.ColorDrawable",
    "android.os.Build",
    "android.view.WindowManager",
    "androidx.compose.runtime.SideEffect",
    "androidx.compose.ui.platform.LocalView",
    "androidx.compose.ui.window.DialogWindowProvider",
    "androidx.compose.ui.draw.blur",
    "androidx.compose.ui.draw.shadow",
    "androidx.compose.ui.draw.drawWithContent",
    "androidx.compose.ui.geometry.Offset",
    "androidx.compose.ui.graphics.Brush",
    "androidx.compose.animation.core.LinearEasing",
    "androidx.compose.animation.core.animateFloatAsState",
    "androidx.compose.animation.core.tween",
    "androidx.compose.runtime.getValue",
    "androidx.compose.runtime.setValue",
    "androidx.compose.runtime.mutableStateOf",
    "androidx.compose.runtime.LaunchedEffect",
    "kotlinx.coroutines.delay",
    "androidx.compose.foundation.Image",
    "androidx.compose.ui.res.painterResource",
    "androidx.compose.ui.layout.ContentScale",
):
    add_import(menu, package)
b = require(menu)

def normalize_menu_color(source: str, name: str, color: str) -> str:
    pattern = rf'(?m)^(\s*private val {re.escape(name)}\s*=\s*)Color\([^)]*\)(.*)$'
    updated, count = re.subn(pattern, rf'\g<1>Color({color})\g<2>', source, count=1)
    if count != 1:
        raise SystemExit(f"Cannot set dark transparent BL-Menu color: {name}")
    return updated

b = normalize_menu_color(b, "BMenuSurface", "0xB20A111B")
b = normalize_menu_color(b, "BMenuCard", "0x6617212D")
b = normalize_menu_color(b, "BMenuLine", "0x55E5F2FC")
b = normalize_menu_color(b, "BMenuSelected", "0x7A3A5873")
b = b.replace("Color(0xE8F0F4F8)", "Color(0xB20A111B)")
b = b.replace("Color(0xBFFFFFFF)", "Color(0x6617212D)")

# The modern BL-Menu is a Compose overlay inside GameActivity, not the upstream Dialog.
# Do not call WindowManager/DialogWindowProvider on a view that is not hosted by a Dialog.
# Use the actual translucent Compose material and polished glass rim.
b = b.replace("private val BMenuSurface = Color(0xB20A111B)", "private val BMenuSurface = Color(0x72101824)")
b = b.replace("private val BMenuCard = Color(0x6617212D)", "private val BMenuCard = Color(0x4617212D)")
b = b.replace("private val BMenuSelected = Color(0x7A3A5873)", "private val BMenuSelected = Color(0x6A54718D)")
b = b.replace("private val BMenuLine = Color(0x55E5F2FC)", "private val BMenuLine = Color(0x38E5F2FC)")

dialog_anchor = """    Dialog(
        onDismissRequest = onDismiss,
        properties = DialogProperties(usePlatformDefaultWidth = false, decorFitsSystemWindows = false)
    ) {
        val panelShape = RoundedCornerShape(22.dp)"""
dialog_new = """    Dialog(
        onDismissRequest = onDismiss,
        properties = DialogProperties(usePlatformDefaultWidth = false, decorFitsSystemWindows = false)
    ) {
        val menuWindowView = LocalView.current
        SideEffect {
            val menuWindow = (menuWindowView.parent as? DialogWindowProvider)?.window
            if (menuWindow != null && Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                menuWindow.setBackgroundDrawable(ColorDrawable(android.graphics.Color.TRANSPARENT))
                val attrs = menuWindow.attributes
                val desiredFlags = attrs.flags or WindowManager.LayoutParams.FLAG_BLUR_BEHIND or
                    WindowManager.LayoutParams.FLAG_DIM_BEHIND
                val changed = attrs.flags != desiredFlags ||
                    attrs.blurBehindRadius != 32 || attrs.dimAmount != 0.12f
                attrs.flags = desiredFlags
                attrs.blurBehindRadius = 32
                attrs.dimAmount = 0.12f
                if (changed) menuWindow.attributes = attrs
                menuWindow.setBackgroundBlurRadius(24)
            }
        }
        var menuGlassTarget by remember { mutableStateOf(-0.3f) }
        val menuGlassReflection by animateFloatAsState(
            targetValue = menuGlassTarget,
            animationSpec = tween(5600, easing = LinearEasing),
            label = "bounty-bmenu-glass-reflection"
        )
        LaunchedEffect(Unit) {
            while (true) {
                menuGlassTarget = 1.3f
                delay(5600)
                menuGlassTarget = -0.3f
                delay(5600)
            }
        }
        val panelShape = RoundedCornerShape(22.dp)"""
if dialog_anchor not in b:
    raise SystemExit("Actual BL-Menu full-screen Dialog host anchor has changed.")
b = b.replace(dialog_anchor, dialog_new, 1)

# The user image is the BL-Menu backdrop; blur the picture behind the transparent menu,
# not the game itself. Keep a dark tint solely for legibility.
video_pattern = r"(?m)^            if \(sharedVideoFile\.isFile\) \{\n[\s\S]*?^            \}"
background_image = """            Image(
                painter = painterResource(com.israadev.nuxlauncher.R.drawable.bounty_background_secondary),
                contentDescription = null,
                contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxSize().blur(14.dp)
            )
            Box(Modifier.fillMaxSize().background(Color(0x28040810)))"""
b, video_count = re.subn(video_pattern, background_image, b, count=1)
if video_count != 1 and "R.drawable.bounty_background_secondary" not in b:
    raise SystemExit("Could not replace the BL-Menu video layer with the user's blurred photo.")

panel_anchor = """.clip(panelShape)
                    .background(BMenuSurface)
                    .border(1.dp, BMenuLine, panelShape)"""
panel_new = """.shadow(22.dp, panelShape, clip = false)
                    .clip(panelShape)
                    .background(BMenuSurface)
                    .drawWithContent {
                        drawContent()
                        val x = size.width * menuGlassReflection
                        drawRect(
                            Brush.linearGradient(
                                colors = listOf(
                                    Color.Transparent,
                                    Color.White.copy(alpha = 0.025f),
                                    Color(0xFF9BDFFF).copy(alpha = 0.09f),
                                    Color.White.copy(alpha = 0.035f),
                                    Color.Transparent
                                ),
                                start = Offset(x - size.width * 0.3f, 0f),
                                end = Offset(x + size.width * 0.3f, size.height)
                            )
                        )
                    }
                    .border(1.dp, BMenuLine, panelShape)"""
if panel_anchor not in b:
    raise SystemExit("Could not locate main BL-Menu glass panel surface.")
b = b.replace(panel_anchor, panel_new, 1)

# Add a smooth entrance/exit to the right-hand menu panel; keep all old callbacks and page state intact.
if "visible = showRight," not in b:
    start = b.find("if (showRight) Column(")
    if start >= 0:
        col_start = b.find("Column(", start)
        open_paren = b.find("(", col_start)
        depth = 0
        quote = False
        escape = False
        close_paren = -1
        for i in range(open_paren, len(b)):
            ch = b[i]
            if quote:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    quote = False
                continue
            if ch == '"':
                quote = True
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    close_paren = i
                    break
        if close_paren < 0:
            raise SystemExit("Cannot locate BL-Menu panel Column call.")
        block_open = b.find("{", close_paren)
        if block_open < 0:
            raise SystemExit("Cannot locate BL-Menu panel content.")
        depth = 0
        quote = False
        escape = False
        block_close = -1
        for i in range(block_open, len(b)):
            ch = b[i]
            if quote:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    quote = False
                continue
            if ch == '"':
                quote = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    block_close = i
                    break
        if block_close < 0:
            raise SystemExit("Cannot close BL-Menu panel content block.")
        prefix = """AnimatedVisibility(
                visible = showRight,
                enter = fadeIn(tween(190)) + scaleIn(tween(220), initialScale = 0.97f) +
                    slideInHorizontally(tween(220)) { it / 18 },
                exit = fadeOut(tween(120)) + scaleOut(tween(140), targetScale = 0.98f) +
                    slideOutHorizontally(tween(140)) { it / 18 }
            ) {
                """
        replacement = prefix + b[col_start:block_close + 1] + "\n            }"
        b = b[:start] + replacement + b[block_close + 1:]

# Ensure labels in toggle settings are clickable and the whole row responds like a glass button.
if "private fun BMenuSettingToggle(" in b and "val rowScale by animateFloatAsState" not in b:
    b = b.replace(
        """    val shape = RoundedCornerShape(13.dp)
    Row(
        modifier = Modifier.fillMaxWidth().clip(shape)""",
        """    val shape = RoundedCornerShape(13.dp)
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val rowScale by animateFloatAsState(
        targetValue = if (pressed) 0.985f else 1f,
        animationSpec = tween(120),
        label = "bmenu-setting-row-press"
    )
    Row(
        modifier = Modifier.fillMaxWidth().scale(rowScale).clip(shape)""",
        1
    )
    b = b.replace(
        """.border(1.dp, Color.White.copy(alpha = 0.18f), shape)
            .padding(start = 11.dp""",
        """.border(1.dp, Color.White.copy(alpha = 0.18f), shape)
            .clickable(interactionSource = interaction, indication = null) { onCheckedChange(!checked) }
            .padding(start = 11.dp""",
        1
    )

menu.write_text(b, encoding="utf-8")

# 7. Make the startup animation use the user's primary artwork behind the intro glass panel.
splash = ROOT / "BL-CLIENT-ANDROID/BLLaunchExperience.kt"
add_import(splash, "androidx.compose.foundation.Image")
if not splash.is_file():
    raise SystemExit("BOUNTY startup splash source is missing.")
sp = require(splash)
sp = sp.replace(
    """    Box(Modifier.fillMaxSize()) {
        // Аниме-видео уже рисуется общим слоем DashboardScreen ниже заставки.""",
    """    Box(Modifier.fillMaxSize()) {
        Image(
            painter = painterResource(com.israadev.nuxlauncher.R.drawable.bounty_background_primary),
            contentDescription = null,
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize()
        )
        // Аниме-фон пользователя остаётся под стеклянной заставкой."""
)
sp = sp.replace("Text(\n            \"BOUNTY LAUNCHER  •  ANDROID\",", "Text(\n            \"BOUNTY CLIENT  •  MINECRAFT JAVA\",")
splash.write_text(sp, encoding="utf-8")

# 8. Russian app identity and exact icon name.
strings = APP / "src/main/res/values/strings.xml"
if strings.is_file():
    st = strings.read_text(encoding="utf-8")
    st = re.sub(r'<string name="app_name">.*?</string>', '<string name="app_name">BOUNTY CLIENT</string>', st, count=1)
    strings.write_text(st, encoding="utf-8")
manifest = APP / "src/main/AndroidManifest.xml"
m = require(manifest).replace('android:label="Bounty Launcher"', 'android:label="BOUNTY CLIENT"')
manifest.write_text(m, encoding="utf-8")

# Final guardrails: the true blur, custom art, legacy settings and scroll behavior must all be present.
checks = {
    "user background primary": RES / "drawable-nodpi/bounty_background_primary.webp",
    "user background secondary": RES / "drawable-nodpi/bounty_background_secondary.webp",
    "user app icon": RES / "mipmap-xxxhdpi/bl_client_launcher_icon.png",
}
missing = [label for label, path in checks.items() if not path.is_file() or path.stat().st_size == 0]
if missing:
    raise SystemExit("Missing required BOUNTY resources: " + ", ".join(missing))
if 'setStyle("liquid")' not in require(amber_ui):
    raise SystemExit("Liquid Glass was not made the active app style.")
if "R.drawable.bounty_background_primary" not in require(dashboard):
    raise SystemExit("The user's primary wallpaper is not wired into the shared app background.")
versions_source = require(versions)
secondary_image_call = "painter = painterResource(id = R.drawable.bounty_background_secondary)"
if secondary_image_call not in versions_source:
    page_start = versions_source.find("fun BLVersionsPage(")
    if page_start < 0:
        raise SystemExit("Cannot locate BLVersionsPage for the final wallpaper wiring.")
    root_box_pattern = re.compile(
        r"(?m)^(\s*)Box\(modifier\s*=\s*modifier\.fillMaxSize\(\)\)\s*\{"
    )
    root_match = root_box_pattern.search(versions_source, page_start)
    if root_match is None:
        raise SystemExit("Cannot locate the Versions root Box for the final wallpaper wiring.")
    indent = root_match.group(1) + "    "
    root_image = (
        indent + "Image(\n"
        + indent + "    painter = painterResource(id = R.drawable.bounty_background_secondary),\n"
        + indent + "    contentDescription = null,\n"
        + indent + "    contentScale = ContentScale.Crop,\n"
        + indent + "    modifier = Modifier.fillMaxSize()\n"
        + indent + ")\n"
    )
    insert_at = root_match.end()
    versions_source = versions_source[:insert_at] + "\n" + root_image + versions_source[insert_at:]
    versions.write_text(versions_source, encoding="utf-8")
    versions_source = require(versions)
if secondary_image_call not in versions_source:
    raise SystemExit("The secondary user photo is not rendered as the Versions screen background.")
menu_source = require(menu)
if "WindowManager.LayoutParams.FLAG_BLUR_BEHIND" not in menu_source or "menuWindow.setBackgroundBlurRadius(24)" not in menu_source:
    raise SystemExit("The in-game BL-Menu has no real Android Dialog backdrop blur.")
if "R.drawable.bounty_background_secondary" not in menu_source or "menuGlassReflection" not in menu_source:
    raise SystemExit("The in-game BL-Menu user-photo glass background/reflection is missing.")
if "private val BMenuSurface = Color(0x72101824)" not in menu_source or "private val BMenuCard = Color(0x4617212D)" not in menu_source:
    raise SystemExit("The in-game BL-Menu dark transparent glass material is missing.")
if "settings: LauncherSettings" not in require(menu) or "recordQuality" not in require(menu) or "gyroSmoothing" not in require(menu):
    raise SystemExit("One or more legacy BL-Menu settings were lost.")
if ".verticalScroll(pageScrollState)" not in require(versions) or "compactHeaderVisible" not in require(versions):
    raise SystemExit("The Versions header/filters are not in the scroll-aware layout.")
print("BOUNTY CLIENT 1.2.0: dark Liquid Glass, two user wallpapers, original user icon, BL-Menu blur/animation, restored legacy controls and scroll-aware Versions header validated.")
