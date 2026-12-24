#!/usr/bin/env python3
from pathlib import Path
import shutil
import zipfile
import re
import base64

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
CUSTOM = ROOT / "BL-CLIENT-ANDROID"

def once(src: str, old: str, new: str, label: str, count: int = 1) -> str:
    found = src.count(old)
    if found != count:
        raise SystemExit(f"{label}: expected {count} match(es), found {found}")
    return src.replace(old, new, count)

def add_import(src: str, line: str) -> str:
    if line not in src:
        src = src.replace("\n\n", "\n" + line + "\n\n", 1)
    return src

def read(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"Required source is missing: {path}")
    return path.read_text(encoding="utf-8")

def write(path: Path, src: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(src, encoding="utf-8")

# 1) Install the supplied BOUNTY backgrounds into Android resources/assets.
archive = CUSTOM / "assets/bounty-backgrounds.zip"
if not archive.is_file():
    parts = sorted((CUSTOM / "assets").glob("bounty-bg-part-*.b64"))
    if parts:
        archive.parent.mkdir(parents=True, exist_ok=True)
        encoded = "".join(part.read_text(encoding="ascii").strip() for part in parts)
        archive.write_bytes(base64.b64decode(encoded, validate=True))
temp = ROOT / ".bounty-backgrounds-stage"
if archive.is_file():
    if temp.exists():
        shutil.rmtree(temp)
    temp.mkdir(parents=True)
    with zipfile.ZipFile(archive) as zf:
        zf.extractall(temp)
else:
    # CI can still compile the functional UI when custom media has not been uploaded yet.
    # These are neutral legacy-image fallbacks, not the user's supplied backgrounds.
    assets = CUSTOM / "assets"
    temp.mkdir(parents=True, exist_ok=True)
    fallbacks = {
        "bg_fps.webp": "bl_home_background.webp",
        "bg_accounts.webp": "bl_minecraft_world.webp",
        "bg_mods.webp": "bl_home_background.webp",
        "bg_settings.webp": "bl_home_background.webp",
        "bg_crosshair.webp": "bl_minecraft_world.webp",
        "bg_download.webp": "bl_minecraft_world.webp",
        "bl_game_entry.webp": "bl_client_icon.webp"
    }
    for target, source_name in fallbacks.items():
        source = assets / source_name
        if not source.is_file():
            raise SystemExit(f"Fallback image is missing: {source}")
        shutil.copy2(source, temp / target)

drawable = APP / "src/main/res/drawable-nodpi"
drawable.mkdir(parents=True, exist_ok=True)
for name in (
    "bg_fps.webp", "bg_accounts.webp", "bg_mods.webp",
    "bg_settings.webp", "bg_crosshair.webp", "bg_download.webp",
    "bl_game_entry.webp"
):
    source = temp / name
    if not source.is_file() or source.stat().st_size < 1000:
        raise SystemExit(f"Background asset is missing or empty: {name}")
    shutil.copy2(source, drawable / name)

if archive.is_file():
    video_dir = APP / "src/main/assets/bounty-backgrounds"
    video_dir.mkdir(parents=True, exist_ok=True)
    for name in ("bl_home_loop.mp4", "bl_game_loading.mp4"):
        source = temp / name
        if not source.is_file() or source.stat().st_size < 10000:
            raise SystemExit(f"Background video is missing or empty: {name}")
        shutil.copy2(source, video_dir / name)
shutil.rmtree(temp, ignore_errors=True)

# 2) Main page: loop the bundled video while the home screen is visible.
home = JAVA / "ui/screens/BLHomeScene.kt"
s = read(home)
for imp in (
    "import com.israadev.nuxlauncher.ui.components.HomeVideoLayer",
    "import kotlinx.coroutines.Dispatchers",
    "import kotlinx.coroutines.withContext",
    "import java.io.File"
):
    s = add_import(s, imp)
anchor = '    val context = LocalContext.current\n'
block = '''    val context = LocalContext.current
    val homeVideoFile = remember(context) { File(context.filesDir, "bounty-backgrounds/bl_home_loop.mp4") }
    var homeVideoReady by remember { mutableStateOf(false) }
    LaunchedEffect(homeVideoFile) {
        homeVideoReady = withContext(Dispatchers.IO) {
            runCatching {
                homeVideoFile.parentFile?.mkdirs()
                if (!homeVideoFile.isFile || homeVideoFile.length() < 10000L) {
                    context.assets.open("bounty-backgrounds/bl_home_loop.mp4").use { input ->
                        homeVideoFile.outputStream().use { output -> input.copyTo(output) }
                    }
                }
                homeVideoFile.isFile && homeVideoFile.length() >= 10000L
            }.getOrDefault(false)
        }
    }
'''
s = once(s, anchor, block, "home video setup")
old = '''        Image(
            painter = painterResource(com.israadev.nuxlauncher.R.drawable.bl_home_background),
            contentDescription = "Фон BOUNTY CLIENT",
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize()
        )'''
new = '''        if (homeVideoReady) {
            HomeVideoLayer(
                file = homeVideoFile,
                volume = 0f,
                playing = true,
                ambient = null,
                onFrameReady = {},
                onFailed = { homeVideoReady = false },
                modifier = Modifier.fillMaxSize()
            )
        } else {
            Image(
                painter = painterResource(com.israadev.nuxlauncher.R.drawable.bl_home_background),
                contentDescription = "Фон BOUNTY CLIENT",
                contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxSize()
            )
        }'''
s = once(s, old, new, "home video surface")
write(home, s)

# 3) Game launch/loading: use the supplied loop video and transparent BOUNTY logo.
loading = JAVA / "ui/components/GameLoadingOverlay.kt"
s = read(loading)
for imp in (
    "import androidx.compose.ui.res.painterResource",
    "import androidx.compose.runtime.LaunchedEffect",
    "import androidx.compose.runtime.remember",
    "import androidx.compose.runtime.mutableStateOf",
    "import androidx.compose.runtime.getValue",
    "import androidx.compose.runtime.setValue",
    "import androidx.compose.foundation.layout.heightIn",
    "import com.israadev.nuxlauncher.R"
):
    s = add_import(s, imp)
anchor = '    val context = LocalContext.current\n'
block = '''    val context = LocalContext.current
    val launchVideoFile = remember(context) { File(context.filesDir, "bounty-backgrounds/bl_game_loading.mp4") }
    var launchVideoReady by remember(visible) { mutableStateOf(false) }
    LaunchedEffect(visible, launchVideoFile) {
        if (visible) {
            launchVideoReady = withContext(Dispatchers.IO) {
                runCatching {
                    launchVideoFile.parentFile?.mkdirs()
                    if (!launchVideoFile.isFile || launchVideoFile.length() < 10000L) {
                        context.assets.open("bounty-backgrounds/bl_game_loading.mp4").use { input ->
                            launchVideoFile.outputStream().use { output -> input.copyTo(output) }
                        }
                    }
                    launchVideoFile.isFile && launchVideoFile.length() >= 10000L
                }.getOrDefault(false)
            }
        }
    }
'''
s = once(s, anchor, block, "launch video setup")
video_layer = '''        if (launchVideoReady) {
            HomeVideoLayer(
                file = launchVideoFile,
                volume = 0f,
                playing = visible,
                ambient = null,
                onFrameReady = {},
                onFailed = { launchVideoReady = false },
                modifier = Modifier.fillMaxSize()
            )
        }
'''
# Insert the video as the first child of the full-screen loading container. This is
# independent of translated comments or whether the panorama fallback is present.
if "HomeVideoLayer(" not in s:
    # Accept either the normal BoxWithConstraints root or a plain Box introduced
    # by an earlier loading-screen patch.
    container_match = re.search(r"\b(?:BoxWithConstraints|Box)\s*\(", s)
    if container_match is None:
        raise SystemExit("Minecraft loading root container was not found.")
    box_start = container_match.start()
    closing = re.search(r"(?m)^[ \t]*\)[ \t]*\{[ \t]*\r?$", s[box_start:])
    if closing is None:
        raise SystemExit("Minecraft loading container closing line was not found after BoxWithConstraints.")
    box_open = box_start + closing.start()
    insert_at = box_start + closing.end()
    if s[insert_at:insert_at + 2] == "\r\n":
        insert_at += 2
    elif s[insert_at:insert_at + 1] == "\n":
        insert_at += 1
    else:
        raise SystemExit("Minecraft loading container opening brace has no line ending.")
    s = s[:insert_at] + video_layer + s[insert_at:]

# Place the BOUNTY logo above the progress information without replacing the loading layout.
logo = '''        Image(
            painter = painterResource(R.drawable.bl_game_entry),
            contentDescription = "BOUNTY CLIENT",
            contentScale = ContentScale.Fit,
            modifier = Modifier
                .align(Alignment.TopCenter)
                .padding(top = 24.dp)
                .fillMaxWidth(0.72f)
                .heightIn(max = 128.dp)
        )
'''
if "R.drawable.bl_game_entry" not in s:
    # The 1.0.16 loading overlay is a custom Box, not the upstream Amber layout.
    # Put the logo after the video layer so it stays visible above the moving background.
    if video_layer in s:
        pos = s.find(video_layer) + len(video_layer)
    else:
        container_match = re.search(r"\b(?:BoxWithConstraints|Box)\s*\(", s)
        if container_match is None:
            raise SystemExit("Loading screen root container for logo was not found.")
        opening = re.search(r"(?m)^[ \t]*\)[ \t]*\{[ \t]*\r?$", s[container_match.start():])
        if opening is None:
            raise SystemExit("Loading screen root opening brace for logo was not found.")
        pos = container_match.start() + opening.end()
        if s[pos:pos + 2] == "\r\n":
            pos += 2
        elif s[pos:pos + 1] == "\n":
            pos += 1
    s = s[:pos] + logo + s[pos:]
write(loading, s)

# GameLogArchive requires the Activity context; keep the receiver explicit when these
# calls are compiled inside Compose/view-scoped setup code.
game_activity = JAVA / "GameActivity.kt"
s = read(game_activity)
s = s.replace("GameLogArchive.archiveIfNeeded(this)", "GameLogArchive.archiveIfNeeded(this@GameActivity)")
s = s.replace("GameLogArchive.beginSession(this,", "GameLogArchive.beginSession(this@GameActivity,")
write(game_activity, s)

# 4) The Minecraft download window uses the supplied room background, cropped to fill.
download = JAVA / "ui/dialogs/NuxDownloadProgressDialog.kt"
s = read(download)
for imp in (
    "import androidx.compose.foundation.Image",
    "import androidx.compose.ui.layout.ContentScale",
    "import androidx.compose.ui.res.painterResource",
    "import com.israadev.nuxlauncher.R"
):
    s = add_import(s, imp)
if "R.drawable.bg_download" not in s:
    root = re.search(r"(?m)^([ \t]*)Box\(Modifier\.fillMaxSize\(\)\.background\(Color\(0xFF050609\)\)\) \{\s*$", s)
    if root is None:
        root = re.search(r"(?m)^([ \t]*)BoxWithConstraints\(modifier = Modifier\.fillMaxSize\(\)\) \{\s*$", s)
    if root is None:
        raise SystemExit("Download dialog full-screen container was not found.")
    indent = root.group(1) + "    "
    insertion = """
{0}Image(
{0}    painter = painterResource(R.drawable.bg_download),
{0}    contentDescription = null,
{0}    contentScale = ContentScale.Crop,
{0}    modifier = Modifier.fillMaxSize()
{0})
{0}Box(Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.48f)))
""".format(indent)
    s = s[:root.end()] + insertion + s[root.end():]
write(download, s)

# 5) Section backdrops: they cover the display without stretching and keep text readable.
dashboard = JAVA / "ui/screens/DashboardScreen.kt"
s = read(dashboard)
for imp in (
    "import androidx.compose.ui.res.painterResource",
    "import com.israadev.nuxlauncher.R"
):
    s = add_import(s, imp)
anchor = '''            if (currentTab != "home") {
                Box(
                    modifier = Modifier
                        .fillMaxSize()
                        .background(scrim)
                )
            }'''
insert = '''            val bountySectionBackground = when (currentTab) {
                "fps", "graphics" -> R.drawable.bg_fps
                "accounts" -> R.drawable.bg_accounts
                "mods", "instance_content" -> R.drawable.bg_mods
                "settings", "recording_stream" -> R.drawable.bg_settings
                "crosshair" -> R.drawable.bg_crosshair
                else -> 0
            }
            if (currentTab != "home" && bountySectionBackground != 0) {
                Image(
                    painter = painterResource(bountySectionBackground),
                    contentDescription = null,
                    contentScale = ContentScale.Crop,
                    modifier = Modifier.fillMaxSize()
                )
                Box(
                    Modifier.fillMaxSize().background(
                        Brush.verticalGradient(
                            listOf(
                                Color.Black.copy(alpha = 0.20f),
                                Color.Black.copy(alpha = 0.14f),
                                Color.Black.copy(alpha = 0.30f)
                            )
                        )
                    )
                )
            }
            if (currentTab != "home") {
                Box(
                    modifier = Modifier
                        .fillMaxSize()
                        .background(scrim)
                )
            }'''
s = once(s, anchor, insert, "section backgrounds layer")

# Move recording/streamer settings into a separate menu route.
anchor = '''                            "accounts" -> AccountsScreen(
                                onNavigateBack = { currentTab = "home" },
                                onOpenMods = openMods,
                                onOpenSettings = { currentTab = "settings" },
                                modifier = Modifier.fillMaxSize()
                            )
                            else -> SettingsScreen('''
route = '''                            "accounts" -> AccountsScreen(
                                onNavigateBack = { currentTab = "home" },
                                onOpenMods = openMods,
                                onOpenSettings = { currentTab = "settings" },
                                modifier = Modifier.fillMaxSize()
                            )
                            "recording_stream" -> SettingsScreen(
                                onNavigateBack = { currentTab = "home" },
                                onOpenMods = openMods,
                                onOpenAccounts = { currentTab = "accounts" },
                                onOpenGuiEditor = { currentTab = "gui_editor" },
                                onChangeBackground = { showBgDialog = true },
                                embedded = true,
                                compactNav = true,
                                recordingStandalone = true,
                                modifier = Modifier.fillMaxSize()
                            )
                            else -> SettingsScreen('''
s = once(s, anchor, route, "standalone recording route")
write(dashboard, s)

# 6) Settings: remove the old Game/Graphics/Advanced categories; expose recording separately.
settings = JAVA / "ui/screens/SettingsScreen.kt"
s = read(settings)
signature_start = s.find("fun SettingsScreen(")
if signature_start < 0:
    raise SystemExit("SettingsScreen function signature was not found.")
open_paren = s.find("(", signature_start)
depth = 0
quote = None
escaped = False
signature_end = -1
for i in range(open_paren, len(s)):
    ch = s[i]
    if quote:
        if escaped:
            escaped = False
        elif ch == "\\\\":
            escaped = True
        elif ch == quote:
            quote = None
        continue
    if ch in ('"', "'"):
        quote = ch
    elif ch == "(":
        depth += 1
    elif ch == ")":
        depth -= 1
        if depth == 0:
            signature_end = i
            break
if signature_end < 0 or s[signature_end + 1:signature_end + 3] != " {":
    raise SystemExit("SettingsScreen balanced signature boundary was not found.")
signature = s[signature_start:signature_end]
if "recordingStandalone: Boolean = false" not in signature:
    if "modifier: Modifier = Modifier" not in signature:
        raise SystemExit("SettingsScreen modifier parameter was not found.")
    signature = signature.replace(
        "modifier: Modifier = Modifier",
        "recordingStandalone: Boolean = false,\n    modifier: Modifier = Modifier",
        1
    )
    s = s[:signature_start] + signature + s[signature_end:]
section_match = re.search(r"(?m)^([ \t]*)var section by remember[^\r\n]*$", s)
if section_match is None:
    raise SystemExit("SettingsScreen section state declaration was not found.")
s = s[:section_match.start()] + section_match.group(1) + "var section by remember(recordingStandalone) { mutableIntStateOf(if (recordingStandalone) 5 else 1) }" + s[section_match.end():]

# Replace only the Kotlin initializer for categories. Keep every following
# declaration and composable block intact; broad slicing broke SettingsScreen scope.
categories_match = re.search(r"(?m)^([ \t]*)val categories\s*=", s)
if categories_match is None:
    raise SystemExit("SettingsScreen categories declaration was not found.")
categories_start = categories_match.start()
i = s.find("=", categories_match.start()) + 1
stack = []
quote = None
triple_quote = False
line_comment = False
block_comment = False
escaped = False
categories_end = None
while i < len(s):
    ch = s[i]
    nxt = s[i + 1] if i + 1 < len(s) else ""
    if line_comment:
        if ch == "\n":
            line_comment = False
    elif block_comment:
        if ch == "*" and nxt == "/":
            block_comment = False
            i += 1
    elif quote:
        if triple_quote:
            if s.startswith('"""', i):
                quote = None
                triple_quote = False
                i += 2
        elif escaped:
            escaped = False
        elif ch == "\\":
            escaped = True
        elif ch == quote:
            quote = None
    elif ch == "/" and nxt == "/":
        line_comment = True
        i += 1
    elif ch == "/" and nxt == "*":
        block_comment = True
        i += 1
    elif ch == '"':
        if s.startswith('"""', i):
            quote = '"'
            triple_quote = True
            i += 2
        else:
            quote = '"'
    elif ch == "'":
        quote = "'"
    elif ch in "([{":
        stack.append(ch)
    elif ch in ")]}":
        if stack:
            stack.pop()
        if not stack:
            j = i + 1
            while j < len(s) and s[j] in " \t":
                j += 1
            if s.startswith("else", j) or (j < len(s) and s[j] in "{}."):
                pass
            else:
                categories_end = i + 1
                break
    i += 1
if categories_end is None:
    raise SystemExit("Could not find the end of SettingsScreen categories initializer.")
new_categories = '''    val categories = if (recordingStandalone) {
        listOf(Triple(5, Tr.t("Запись и стрим"), Icons.Outlined.Videocam))
    } else {
        listOf(
            Triple(1, Tr.t("Управление"), Icons.Outlined.SportsEsports),
            Triple(2, Tr.t("Внешний вид"), Icons.Outlined.Image),
            Triple(4, Tr.t("Движок"), Icons.Outlined.Memory),
            Triple(3, Tr.t("О программе"), Icons.Outlined.Info)
        )
    }'''
s = s[:categories_start] + new_categories + s[categories_end:]
# The upstream settings labels have changed between launcher revisions and
# localization passes. Match each page by its stable visible title fragment;
# if a page was already moved/removed by an earlier patch, do not abort the build.
def set_page_visibility(title_fragment: str, visibility: str, label: str) -> None:
    global s
    pattern = re.compile(
        r'(SettingsPage\(\s*(?:"[^"]*"|Tr\.t\("[^"]*"[^)]*\))\s*,\s*)([^)]*)(\)\s*\{)',
        re.S
    )
    matches = list(pattern.finditer(s))
    for match in matches:
        title = match.group(0).split(",", 1)[0]
        if title_fragment.lower() in title.lower():
            s = s[:match.start(2)] + visibility + s[match.end(2):]
            return
    print("Optional settings page already absent or renamed: " + label)

set_page_visibility("Performa", "false", "hide game performance page")
set_page_visibility("Grafis", "false", "hide settings graphics page")
set_page_visibility("Rekam", "recordingStandalone && (searching || section == 5)", "move recording page")
set_page_visibility("Lanjutan", "false", "hide advanced page")
set_page_visibility("Tentang", "!recordingStandalone && (searching || section == 3)", "rename client page")
s = re.sub(
    r'if\s*\(searching\s*\|\|\s*section\s*==\s*4\s*\)\s*\{',
    'if (!recordingStandalone && (searching || section == 4)) {',
    s,
    count=1
)
write(settings, s)

# 7) Make the old per-row stagger disappear. The full glass panel still fades in smoothly.
chrome = JAVA / "ui/screens/BLLauncherChrome.kt"
s = read(chrome)
s = once(
    s,
    '    BLQuickNavItem("Настройки", "settings", Icons.Outlined.Settings),\n',
    '    BLQuickNavItem("Запись и стрим", "recording_stream", Icons.Outlined.Videocam),\n    BLQuickNavItem("Настройки", "settings", Icons.Outlined.Settings),\n    BLQuickNavItem("О клиенте", "about", Icons.Outlined.Info)',
    "add standalone recording menu item"
)
s = once(s, '                        visibleItems.forEachIndexed { index, item ->', '                        visibleItems.forEach { item ->', "remove indexed navigation animation")
s = once(s, '                                delayMillis = index * 24,\n', '', "remove menu stagger delay")
pattern = re.compile(r'@Composable\nprivate fun BLQuickNavRow\(.*?(?=\n@Composable|\Z)', re.S)
replacement = '''@Composable
private fun BLQuickNavRow(
    item: BLQuickNavItem,
    selected: Boolean,
    onClick: () -> Unit
) {
    val shape = RoundedCornerShape(11.dp)
    Surface(
        modifier = Modifier
            .fillMaxWidth()
            .clip(shape)
            .clickable(onClick = onClick),
        shape = shape,
        color = if (selected) Color.White.copy(alpha = 0.12f) else Color.White.copy(alpha = 0.035f),
        border = androidx.compose.foundation.BorderStroke(
            1.dp,
            if (selected) Color.White.copy(alpha = 0.22f) else Color.Transparent
        )
    ) {
        Row(
            Modifier.fillMaxWidth().padding(horizontal = 10.dp, vertical = 9.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Icon(
                imageVector = item.icon,
                contentDescription = null,
                tint = if (selected) Color.White else BLNavMuted,
                modifier = Modifier.size(18.dp)
            )
            Text(
                text = item.label,
                color = if (selected) Color.White else BLNavWhite.copy(alpha = 0.88f),
                fontSize = 11.sp,
                fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )
        }
    }
}
'''
m = pattern.search(s)
if not m:
    raise SystemExit("Navigation row function not found")
s = s[:m.start()] + replacement + s[m.end():]
s = s.replace('private val BLNavBlack = Color(0xCF0A0C10)', 'private val BLNavBlack = Color(0xB20A0C10)', 1)
write(chrome, s)

# 8) Ensure FPS and crosshair page cards reveal their full-screen background instead of painting opaque black.
fps = JAVA / "ui/screens/BLFpsSettingsScreen.kt"
if fps.is_file():
    s = read(fps)
    s = s.replace('.background(Color(0xFF080A0D))', '.background(Color(0x66080A0D))', 1)
    write(fps, s)

crosshair = JAVA / "ui/screens/BLCrosshairSettingsScreen.kt"
if crosshair.is_file():
    s = read(crosshair)
    s = s.replace('.background(Color.Black)', '.background(Color.Black.copy(alpha = 0.48f))', 1)
    write(crosshair, s)

# 9) Keep the automatic 6 GB class profile light enough for mid-range mobile GPUs.
graphics = JAVA / "core/settings/BLGraphicsPrefs.kt"
if graphics.is_file():
    s = read(graphics)
    old = '''                totalRamMb < 7000 -> BLGraphicsConfig(
                    preset = "auto", renderDistance = 6, simulationDistance = 5, fpsLimit = 60,
                    graphicsPreset = "fast", clouds = "fast", particles = 1,
                    smoothLighting = true, entityShadows = false,
                    mipmapLevels = 2, entityDistancePercent = 90,
                    biomeBlendRadius = 1, vsync = false
                )'''
    new = '''                totalRamMb < 7000 -> BLGraphicsConfig(
                    preset = "auto", renderDistance = 5, simulationDistance = 5, fpsLimit = 60,
                    graphicsPreset = "fast", clouds = "off", particles = 2,
                    smoothLighting = false, entityShadows = false,
                    mipmapLevels = 0, entityDistancePercent = 70,
                    biomeBlendRadius = 0, vsync = false
                )'''
    s = once(s, old, new, "6 GB mobile auto profile")
    write(graphics, s)

# 10) Translate updater copy and status to Russian; use neutral monochrome controls.
update_ui = JAVA / "ui/components/UpdateSettingsSection.kt"
if update_ui.is_file():
    s = read(update_ui)
    # Keep upstream Indonesian source strings intact: the shared Tr/Text layer
    # translates them consistently to Russian and English at runtime.
    s = s.replace('backgroundColor = AmberUi.Accent,', 'backgroundColor = Color(0xFF252B33),')
    s = s.replace('borderColor = AmberUi.AccentEdge,', 'borderColor = Color.White.copy(alpha = 0.28f),')
    write(update_ui, s)

# 11) Leave updater failure strings in their source language so Tr/Text can
# localize them consistently instead of hard-coding Russian into every locale.

# 12) Put 2/3/4-finger layouts in the toolbar's three-dot handle/menu.
toolbar = JAVA / "ui/screens/ControlEditorToolbar.kt"
t = read(toolbar)
t = add_import(t, "import androidx.compose.foundation.gestures.detectDragGesturesAfterLongPress")
t = once(
    t,
    "    onDragEnd: () -> Unit,\n    onAddButton: () -> Unit,",
    "    onDragEnd: () -> Unit,\n    onFingerPresets: () -> Unit,\n    onAddButton: () -> Unit,",
    "toolbar finger preset callback"
)
t = once(
    t,
    "    val currentOnDragEnd by rememberUpdatedState(onDragEnd)\n",
    "    val currentOnDragEnd by rememberUpdatedState(onDragEnd)\n    val currentOnFingerPresets by rememberUpdatedState(onFingerPresets)\n",
    "toolbar current finger preset callback"
)
t = once(
    t,
    "                .pointerInput(Unit) {\n                    detectDragGestures(\n",
    "                .clickable { currentOnFingerPresets() }\n                .pointerInput(Unit) {\n                    detectDragGesturesAfterLongPress(\n",
    "toolbar three-dot tap and long-press drag"
)
write(toolbar, t)

editor_rel = JAVA / "ui/screens/CustomGuiEditorScreen.kt"
editor = read(editor_rel)
# Remove the separate floating 2/3/4-finger shortcut added by 1.0.21.
pill_pattern = re.compile(
    r"\n\s*Box\(\s*modifier\s*=\s*Modifier\s*\.align\(Alignment\.TopEnd\).*?Text\(\"2 / 3 / 4 ПАЛЬЦА\".*?\n\s*}",
    re.S
)
editor, removed = pill_pattern.subn("", editor, count=1)
if removed != 1 and "2 / 3 / 4 ПАЛЬЦА" in editor:
    raise SystemExit("Could not remove the separate 2/3/4-finger shortcut safely.")
editor = once(
    editor,
    "onDragEnd = { barPosition?.let { ControlEditorPrefs.saveBarPosition(context, it) } },\n                onAddButton = {",
    "onDragEnd = { barPosition?.let { ControlEditorPrefs.saveBarPosition(context, it) } },\n                onFingerPresets = { showFingerPresets = true },\n                onAddButton = {",
    "connect three-dot menu to finger presets"
)
write(editor_rel, editor)

# 13) Ask Android to offer "Keep app data" when the user uninstalls from system Settings.
manifest = APP / "src/main/AndroidManifest.xml"
m = read(manifest)
if 'android:hasFragileUserData="true"' not in m:
    if 'android:hasFragileUserData="false"' in m:
        m = m.replace('android:hasFragileUserData="false"', 'android:hasFragileUserData="true"', 1)
    else:
        m = once(
            m,
            "<application",
            '<application android:hasFragileUserData="true"',
            "enable Android keep-app-data uninstall prompt"
        )
write(manifest, m)


# 14) Store Minecraft data in a visible, uninstall-persistent /BL-Client folder when
# Android's all-files access is granted. Without it, keep a working app-specific fallback;
# after permission is granted, migrate the fallback through the existing safe migration UI.
data_logic_rel = JAVA / "core/storage/DataLocationLogic.kt"
logic = read(data_logic_rel)
logic = logic.replace('const val NEW_DIR_NAME = "amberlauncher"', 'const val NEW_DIR_NAME = "BL-Client"')
if "val previousAppSpecific: List<File> = emptyList()" not in logic:
    logic = once(
        logic,
        "        val legacyInternal: File\n    ) {\n",
        "        val legacyInternal: File,\n        val previousAppSpecific: List<File> = emptyList()\n    ) {\n",
        "persistent storage migration candidates"
    )
    logic = once(
        logic,
        "        val legacyList: List<File> get() = listOfNotNull(legacyPublic, legacyAppExternal, legacyInternal)\n",
        "        val legacyList: List<File> get() = (listOfNotNull(legacyPublic, legacyAppExternal, legacyInternal) + previousAppSpecific).distinctBy { it.absolutePath }\n",
        "include previous app-specific data in migration candidates"
    )
old_mode_new = '''            MODE_NEW -> return Decision(MODE_NEW, c.newDir, persist = false)'''
new_mode_new = '''            MODE_NEW -> {
                if (hasData(c.newDir)) return Decision(MODE_NEW, c.newDir, persist = false)
                val previous = c.legacyList.firstOrNull { hasData(it) }
                return if (previous != null) Decision(MODE_LEGACY, previous, persist = false)
                    else Decision(MODE_NEW, c.newDir, persist = false)
            }'''
if old_mode_new in logic:
    logic = once(logic, old_mode_new, new_mode_new, "recover old app-specific data after enabling shared storage")
write(data_logic_rel, logic)

data_loc_rel = JAVA / "core/storage/DataLocation.kt"
data_loc = read(data_loc_rel)
for imp in (
    "import android.Manifest",
    "import android.content.pm.PackageManager",
    "import android.os.Build",
    "import androidx.core.content.ContextCompat"
):
    data_loc = add_import(data_loc, imp)
old_candidates = '''    private fun candidates(context: Context): DataLocationLogic.Candidates {
        val ext = try {
            context.getExternalFilesDir(null)
        } catch (_: Throwable) {
            null
        }
        val pub = try {
            File(Environment.getExternalStorageDirectory(), DataLocationLogic.LEGACY_DIR_NAME)
        } catch (_: Throwable) {
            null
        }
        return DataLocationLogic.Candidates(
            newDir = File(ext ?: context.filesDir, DataLocationLogic.NEW_DIR_NAME),
            legacyPublic = pub,
            legacyAppExternal = ext?.let { File(it, DataLocationLogic.LEGACY_DIR_NAME) },
            legacyInternal = File(context.filesDir, DataLocationLogic.LEGACY_DIR_NAME)
        )
    }'''
new_candidates = '''    private fun candidates(context: Context): DataLocationLogic.Candidates {
        val ext = try { context.getExternalFilesDir(null) } catch (_: Throwable) { null }
        val shared = try { File(Environment.getExternalStorageDirectory(), "BL-Client") } catch (_: Throwable) { null }
        val oldPublic = try { File(Environment.getExternalStorageDirectory(), DataLocationLogic.LEGACY_DIR_NAME) } catch (_: Throwable) { null }
        val hasSharedAccess = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            Environment.isExternalStorageManager()
        } else {
            ContextCompat.checkSelfPermission(context, Manifest.permission.WRITE_EXTERNAL_STORAGE) == PackageManager.PERMISSION_GRANTED
        }
        val appSpecific = File(ext ?: context.filesDir, DataLocationLogic.NEW_DIR_NAME)
        return DataLocationLogic.Candidates(
            newDir = if (hasSharedAccess && shared != null) shared else appSpecific,
            legacyPublic = oldPublic,
            legacyAppExternal = ext?.let { File(it, DataLocationLogic.LEGACY_DIR_NAME) },
            legacyInternal = File(context.filesDir, DataLocationLogic.LEGACY_DIR_NAME),
            previousAppSpecific = listOfNotNull(
                ext?.let { File(it, "amberlauncher") },
                appSpecific.takeIf { shared == null || it.absolutePath != shared.absolutePath }
            )
        )
    }'''
if old_candidates in data_loc:
    data_loc = once(data_loc, old_candidates, new_candidates, "use shared BL-Client storage with safe fallback")
else:
    raise SystemExit("DataLocation candidates block did not match; storage patch stopped.")
data_loc = data_loc.replace(
    "Folder baru: Android/data/<id aplikasi>/files/amberlauncher (tanpa izin apa pun, dihapus Android bersama",
    "Folder bersama: /storage/emulated/0/BL-Client (memerlukan izin akses semua file; tetap ada setelah aplikasi dihapus). Fallback: Android/data/<id aplikasi>/files/BL-Client"
)
write(data_loc_rel, data_loc)

main_rel = JAVA / "MainActivity.kt"
main = read(main_rel)
main = main.replace(
    "        if (legacyStorage) checkAndRequestStoragePermissions()",
    "        if (legacyStorage || (Build.VERSION.SDK_INT < Build.VERSION_CODES.R && !storageAccessGranted())) checkAndRequestStoragePermissions()"
)
main = main.replace(
    "        val showStorageIntro = legacyStorage &&\n            Build.VERSION.SDK_INT >= Build.VERSION_CODES.R &&",
    "        val showStorageIntro =\n            Build.VERSION.SDK_INT >= Build.VERSION_CODES.R &&"
)
main = main.replace(
    "                try { InstanceManager.init(appCtx) } catch (_: Throwable) {}\n                // Izin baru diberikan: coba pulihkan layout kontrol dari cadangan (jika ada)",
    "                try { InstanceManager.init(appCtx) } catch (_: Throwable) {}\n                if (granted) try { if (StorageMigrationRunner.shouldAutoOffer(appCtx)) StorageMigrationRunner.offer(appCtx) } catch (_: Throwable) {}\n                // Izin baru diberikan: coba pulihkan layout kontrol dari cadangan (jika ada)"
)
write(main_rel, main)

storage_ui_rel = JAVA / "ui/components/StorageSettingsSection.kt"
storage_ui = read(storage_ui_rel)
for imp in (
    "import android.content.Intent",
    "import android.net.Uri",
    "import android.os.Build",
    "import android.os.Environment",
    "import android.provider.Settings"
):
    storage_ui = add_import(storage_ui, imp)
storage_ui = storage_ui.replace(
    'title = "Pindahkan ke Android/data"',
    'title = "Перенести в BL-Client"'
).replace(
    '"Pindahkan data ke folder AmberLauncher sendiri tanpa izin akses semua file. " +\n                "Untung-ruginya dijelaskan dulu sebelum dimulai, dan bisa dibatalkan."',
    '"Перенести версии, миры, моды и настройки в общую папку BL-Client. " +\n                "Данные останутся в памяти телефона после удаления приложения."'
)
old_else = '''    } else {
        SettingRowText(
            title = "Penyimpanan aplikasi",
            desc = "Data disimpan di folder AmberLauncher sendiri (Android/data). " +
                "Data ikut terhapus bila aplikasi dihapus, jadi cadangkan dunia yang penting."
        )
    }'''
new_else = '''    } else if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R && !Environment.isExternalStorageManager()) {
        SettingActionRow(
            title = "Папка BL-Client",
            desc = "Сейчас используется временная папка приложения. Разреши доступ ко всем файлам, чтобы хранить миры, версии и моды в общей папке BL-Client и сохранить их после удаления клиента.",
            actionLabel = "Разрешить",
            onClick = {
                try {
                    context.startActivity(Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION).apply {
                    data = Uri.parse("package:${context.packageName}")
                    })
                } catch (_: Throwable) {
                    try { context.startActivity(Intent(Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION)) } catch (_: Throwable) {}
                }
            }
        )
    } else {
        SettingRowText(
            title = "Папка BL-Client",
            desc = "Игровые версии, библиотеки, миры, моды, ресурспаки и другие данные хранятся в общей папке BL-Client. Она не удаляется вместе с приложением."
        )
    }'''
if old_else in storage_ui:
    storage_ui = once(storage_ui, old_else, new_else, "persistent BL-Client storage settings")
storage_ui = storage_ui.replace(r"package:\${context.packageName}", "package:" + "$" + "{context.packageName}")
write(storage_ui_rel, storage_ui)

intro_rel = JAVA / "ui/dialogs/AmberStorageIntro.kt"
intro = read(intro_rel)
intro = intro.replace(
    "Data AmberLauncher kamu masih di folder lama pada penyimpanan HP, dan membacanya butuh izin akses " +
        "ke semua file. Kamu juga bisa memindahkannya ke folder AmberLauncher sendiri, tanpa izin, lewat " +
        "Pengaturan, bagian Penyimpanan data.",
    "Чтобы хранить версии Minecraft, миры, моды и ресурспаки в общей папке BL-Client, которая останется после удаления приложения, разреши доступ ко всем файлам. Старые данные будут безопасно перенесены в BL-Client."
).replace(
    "Nyalakan izin akses ke semua file untuk AmberLauncher, lalu kembali ke sini.",
    "Включи доступ ко всем файлам для BOUNTY CLIENT, затем вернись сюда."
).replace(
    "Kalau memilih Nanti, game tetap bisa dipakai. Datanya disimpan di folder privat aplikasi yang tidak mudah dibuka lewat pengelola file.",
    "Если выбрать «Позже», клиент продолжит работать, но данные останутся во временной папке приложения и могут удалиться вместе с ним."
)
write(intro_rel, intro)

migration_dialog_rel = JAVA / "ui/dialogs/AmberStorageMigration.kt"
migration_dialog = read(migration_dialog_rel)
migration_dialog = migration_dialog.replace("Android/data", "BL-Client")
migration_dialog = migration_dialog.replace("AmberLauncher", "BL-Client")
write(migration_dialog_rel, migration_dialog)

print("BOUNTY CLIENT 1.0.22 backgrounds, menu, recording route, settings and mobile defaults applied.")
