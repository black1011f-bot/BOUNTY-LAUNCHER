#!/usr/bin/env python3
"""BL-Client 1.0.36: Dark Glass 5 Mods workspace and embedded community catalogs."""
from pathlib import Path
import re
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("Required source missing: " + rel)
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
        raise SystemExit(label + ": expected one anchor, found " + str(count))
    return source.replace(old, new, 1)

def add_import(source: str, name: str) -> str:
    line = "import " + name
    if line in source:
        return source
    package_end = source.find("\n")
    if package_end < 0:
        raise SystemExit("Missing Kotlin package declaration while adding " + name)
    return source[:package_end + 1] + "\n" + line + source[package_end + 1:]

def matching_brace(source: str, opening: int) -> int:
    depth, state, i = 0, "code", opening
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if state == "code":
            if ch == '"': state = "string"
            elif ch == "'": state = "char"
            elif ch == "/" and nxt == "/": state = "line"; i += 1
            elif ch == "/" and nxt == "*": state = "block"; i += 1
            elif ch == "{": depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0: return i
        elif state == "string":
            if ch == "\\": i += 1
            elif ch == '"': state = "code"
        elif state == "char":
            if ch == "\\": i += 1
            elif ch == "'": state = "code"
        elif state == "line":
            if ch == "\n": state = "code"
        elif state == "block":
            if ch == "*" and nxt == "/": state = "code"; i += 1
        i += 1
    raise SystemExit("Could not match Kotlin braces safely.")

version_file = ROOT / "BL_CLIENT_VERSION"
version = version_file.read_text(encoding="utf-8").strip()
if version == "1.0.36":
    existing = APP / (JAVA + "/ui/screens/ModsScreen.kt")
    if existing.is_file() and "SOURCE_PLANET_MINECRAFT" in existing.read_text(encoding="utf-8"):
        print("BL-Client 1.0.36 Mods patch already applied.")
        raise SystemExit(0)
if version != "1.0.35":
    raise SystemExit("Expected BL_CLIENT_VERSION 1.0.35, found " + repr(version))
version_file.write_text("1.0.36\n", encoding="utf-8")

# brand_bl_java.py runs before this version patch; correct the APK metadata here too.
gradle = read("build.gradle.kts")
gradle, count_code = re.subn(r"(?m)^(\s*versionCode\s*=\s*)\d+\s*$", r"\g<1>1000036", gradle)
if count_code != 1:
    raise SystemExit("Could not set Gradle versionCode to 1000036.")
gradle_lines = gradle.splitlines()
version_line = next((i for i, line in enumerate(gradle_lines)
                     if 'versionName = System.getenv("AMBER_VERSION_NAME")' in line), -1)
if version_line < 0 or version_line + 1 >= len(gradle_lines):
    raise SystemExit("Could not locate Gradle versionName declaration.")
fallback_line = gradle_lines[version_line + 1]
if not fallback_line.strip().startswith("?:"):
    raise SystemExit("Gradle versionName fallback line changed unexpectedly: " + fallback_line.strip())
indent = fallback_line[:len(fallback_line) - len(fallback_line.lstrip())]
gradle_lines[version_line + 1] = indent + '?: "1.0.36"'
write("build.gradle.kts", "\n".join(gradle_lines) + "\n")

# Bundle Baloo 2 variable font with its SIL Open Font License.
font_dir = APP / "src/main/res/font"
font_dir.mkdir(parents=True, exist_ok=True)
font_file = font_dir / "bl_mods_baloo2.ttf"
license_file = APP / "src/main/assets/fonts/Baloo2-OFL.txt"
license_file.parent.mkdir(parents=True, exist_ok=True)
font_urls = (
    "https://raw.githubusercontent.com/google/fonts/main/ofl/baloo2/Baloo2%5Bwght%5D.ttf",
    "https://raw.githubusercontent.com/EkType/Baloo2-Variable/master/fonts/variable/Baloo2%5Bwght%5D.ttf",
)
if not font_file.is_file() or font_file.stat().st_size < 20000:
    last_error = None
    for url in font_urls:
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "BL-Client-build/1.0.36"})
            with urllib.request.urlopen(request, timeout=40) as response:
                data = response.read()
            if len(data) < 20000 or data[:4] not in (b"\x00\x01\x00\x00", b"OTTO"):
                raise ValueError("downloaded file is not a valid TTF/OTF font")
            font_file.write_bytes(data)
            last_error = None
            break
        except Exception as exc:
            last_error = exc
    if last_error is not None:
        raise SystemExit("Could not download official Baloo 2 font: " + str(last_error))
if not license_file.is_file():
    request = urllib.request.Request(
        "https://raw.githubusercontent.com/google/fonts/main/ofl/baloo2/OFL.txt",
        headers={"User-Agent": "BL-Client-build/1.0.36"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        license_file.write_bytes(response.read())

mods_rel = JAVA + "/ui/screens/ModsScreen.kt"
mods = read(mods_rel)

helpers = r'''
private object ModsDarkGlass {
    val Background = Color(0xFF050505)
    val Surface = Color(0xFF141414)
    val SurfaceRaised = Color(0xFF292929)
    val Outline = Color(0x55BDBDBD)
    val OutlineStrong = Color(0x88BDBDBD)
    val Text = Color(0xFFFFFFFF)
    val TextDim = Color(0xFFBDBDBD)
    val Accent = Color(0xFFFFFFFF)
    val AccentSoft = Color(0xFFFFFFFF)
    val AccentEdge = Color(0x66BDBDBD)
    val DarkGray = Color(0xFFFFFFFF)
    val GrayNeutral = Color(0xFFBDBDBD)
    val CardBorder = Color(0x55BDBDBD)
    val SurfaceElevated = Color(0xFF292929)
    val Yellow = Color(0xFFFFFFFF)
    val YellowPale = Color(0x22FFFFFF)
    val ErrorRed = Color(0xFFBDBDBD)
}

private val ModsBaloo2 = FontFamily(
    Font(com.israadev.nuxlauncher.R.font.bl_mods_baloo2, weight = FontWeight.Bold)
)

private const val SOURCE_PLANET_MINECRAFT = "planet_minecraft"
private const val SOURCE_MINECRAFT_INSIDE = "minecraft_inside"

private fun communityCatalogStartUrl(source: String, itemType: String): String =
    when (source) {
        SOURCE_PLANET_MINECRAFT -> when (itemType) {
            "mods" -> "https://www.planetminecraft.com/mods/"
            "resourcepacks" -> "https://www.planetminecraft.com/texture-packs/"
            "datapacks" -> "https://www.planetminecraft.com/data-packs/"
            "worlds" -> "https://www.planetminecraft.com/projects/?platform=1"
            "modpacks" -> "https://www.planetminecraft.com/mods/"
            else -> "https://www.planetminecraft.com/resources/"
        }
        SOURCE_MINECRAFT_INSIDE -> when (itemType) {
            "mods" -> "https://minecraft-inside.ru/mods/"
            "resourcepacks" -> "https://minecraft-inside.ru/resource-packs/"
            "shaderpacks" -> "https://minecraft-inside.ru/shaders/"
            "modpacks" -> "https://minecraft-inside.ru/modpacks/"
            "worlds" -> "https://minecraft-inside.ru/maps/"
            else -> "https://minecraft-inside.ru/"
        }
        else -> "https://www.planetminecraft.com/resources/"
    }

@Composable
private fun ModsDarkSideItem(
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    label: String,
    selected: Boolean,
    onClick: () -> Unit
) {
    val background by animateColorAsState(
        targetValue = if (selected) ModsDarkGlass.SurfaceRaised else ModsDarkGlass.Surface,
        animationSpec = tween(180),
        label = "modsSideBackground"
    )
    val border by animateColorAsState(
        targetValue = if (selected) ModsDarkGlass.OutlineStrong else ModsDarkGlass.Outline,
        animationSpec = tween(180),
        label = "modsSideBorder"
    )
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .height(42.dp)
            .clip(RoundedCornerShape(12.dp))
            .background(background)
            .border(1.dp, border, RoundedCornerShape(12.dp))
            .clickable { onClick() }
            .padding(horizontal = 10.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(9.dp)
    ) {
        Icon(icon, contentDescription = null,
            tint = if (selected) ModsDarkGlass.Text else ModsDarkGlass.TextDim,
            modifier = Modifier.size(18.dp))
        Text(
            text = label,
            color = if (selected) ModsDarkGlass.Text else ModsDarkGlass.TextDim,
            fontFamily = ModsBaloo2,
            fontWeight = FontWeight.Bold,
            fontSize = 12.sp,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis
        )
    }
}

@Composable
private fun ModsDarkSearchField(
    value: String,
    onValueChange: (String) -> Unit,
    placeholder: String,
    modifier: Modifier = Modifier
) {
    Row(
        modifier = modifier
            .height(42.dp)
            .clip(RoundedCornerShape(13.dp))
            .background(ModsDarkGlass.Surface)
            .border(1.dp, ModsDarkGlass.Outline, RoundedCornerShape(13.dp))
            .padding(horizontal = 11.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        Icon(Icons.Outlined.Search, contentDescription = null,
            tint = ModsDarkGlass.TextDim, modifier = Modifier.size(17.dp))
        Box(Modifier.weight(1f)) {
            if (value.isEmpty()) {
                Text(placeholder, color = ModsDarkGlass.TextDim, fontSize = 12.sp,
                    maxLines = 1, overflow = TextOverflow.Ellipsis)
            }
            BasicTextField(
                value = value,
                onValueChange = onValueChange,
                singleLine = true,
                textStyle = TextStyle(color = ModsDarkGlass.Text, fontSize = 12.sp),
                cursorBrush = SolidColor(ModsDarkGlass.Text)
            )
        }
    }
}

@Composable
private fun ModsSiteSearchHint(modifier: Modifier = Modifier) {
    Row(
        modifier = modifier
            .height(42.dp)
            .clip(RoundedCornerShape(13.dp))
            .background(ModsDarkGlass.Surface)
            .border(1.dp, ModsDarkGlass.Outline, RoundedCornerShape(13.dp))
            .padding(horizontal = 12.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        Icon(Icons.Outlined.Search, contentDescription = null,
            tint = ModsDarkGlass.TextDim, modifier = Modifier.size(17.dp))
        Text("Поиск и фильтры — на сайте", color = ModsDarkGlass.TextDim,
            fontSize = 11.sp, maxLines = 1)
    }
}

@Composable
private fun ModsDarkGlassButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    icon: androidx.compose.ui.graphics.vector.ImageVector? = null,
    filled: Boolean = true,
    enabled: Boolean = true
) {
    val background by animateColorAsState(
        targetValue = when {
            !enabled -> ModsDarkGlass.Surface
            filled -> ModsDarkGlass.Text
            else -> ModsDarkGlass.SurfaceRaised
        },
        animationSpec = tween(140),
        label = "modsButtonBackground"
    )
    val foreground = if (filled && enabled) ModsDarkGlass.Background else ModsDarkGlass.Text
    Row(
        modifier = modifier
            .height(38.dp)
            .clip(RoundedCornerShape(12.dp))
            .background(background)
            .border(1.dp, ModsDarkGlass.Outline, RoundedCornerShape(12.dp))
            .clickable(enabled = enabled) { onClick() }
            .padding(horizontal = 12.dp),
        horizontalArrangement = Arrangement.Center,
        verticalAlignment = Alignment.CenterVertically
    ) {
        if (icon != null) {
            Icon(icon, contentDescription = null, tint = foreground, modifier = Modifier.size(16.dp))
            Spacer(Modifier.width(6.dp))
        }
        Text(text, color = foreground, fontFamily = ModsBaloo2,
            fontWeight = FontWeight.Bold, fontSize = 12.sp, maxLines = 1)
    }
}

@Composable
private fun ModsWebToolbarButton(
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    description: String,
    enabled: Boolean = true,
    onClick: () -> Unit
) {
    Box(
        modifier = Modifier
            .size(34.dp)
            .clip(RoundedCornerShape(10.dp))
            .background(ModsDarkGlass.SurfaceRaised)
            .border(1.dp, ModsDarkGlass.Outline, RoundedCornerShape(10.dp))
            .clickable(enabled = enabled) { onClick() },
        contentAlignment = Alignment.Center
    ) {
        Icon(icon, contentDescription = description,
            tint = if (enabled) ModsDarkGlass.Text else ModsDarkGlass.TextDim.copy(alpha = 0.35f),
            modifier = Modifier.size(17.dp))
    }
}

@Composable
private fun ModsCommunityWebPanel(
    source: String,
    itemType: String,
    downloadStatus: String,
    onDownloadStart: (String, String, String, String, String) -> Unit,
    modifier: Modifier = Modifier
) {
    val startUrl = remember(source, itemType) { communityCatalogStartUrl(source, itemType) }
    var webView by remember { mutableStateOf<WebView?>(null) }
    val currentWebView by rememberUpdatedState(webView)
    var pageProgress by remember { mutableStateOf(0) }
    var canGoBack by remember { mutableStateOf(false) }
    var canGoForward by remember { mutableStateOf(false) }
    var pageTitle by remember(source) {
        mutableStateOf(if (source == SOURCE_PLANET_MINECRAFT) "Planet Minecraft" else "Minecraft Inside")
    }
    val latestDownloadCallback by rememberUpdatedState(onDownloadStart)
    val shape = RoundedCornerShape(17.dp)

    DisposableEffect(Unit) {
        onDispose {
            currentWebView?.apply {
                stopLoading()
                loadUrl("about:blank")
                clearHistory()
                removeAllViews()
                destroy()
            }
        }
    }

    Column(
        modifier = modifier
            .fillMaxSize()
            .clip(shape)
            .background(ModsDarkGlass.Surface)
            .border(1.dp, ModsDarkGlass.Outline, shape)
            .padding(9.dp),
        verticalArrangement = Arrangement.spacedBy(7.dp)
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            Column(Modifier.weight(1f)) {
                Text(pageTitle, color = ModsDarkGlass.Text, fontFamily = ModsBaloo2,
                    fontWeight = FontWeight.Bold, fontSize = 15.sp,
                    maxLines = 1, overflow = TextOverflow.Ellipsis)
                Text("Встроенный каталог · " + itemType, color = ModsDarkGlass.TextDim,
                    fontSize = 10.sp, maxLines = 1)
            }
            ModsWebToolbarButton(Icons.AutoMirrored.Outlined.ArrowBack, "Назад", canGoBack) {
                webView?.goBack()
            }
            ModsWebToolbarButton(Icons.Outlined.ChevronRight, "Вперёд", canGoForward) {
                webView?.goForward()
            }
            ModsWebToolbarButton(Icons.Outlined.Refresh, "Обновить") {
                webView?.reload()
            }
            ModsWebToolbarButton(Icons.Outlined.Home, "Главная") {
                webView?.loadUrl(startUrl)
            }
        }

        if (pageProgress in 1..99) {
            LinearProgressIndicator(
                progress = pageProgress / 100f,
                modifier = Modifier.fillMaxWidth().height(2.dp),
                color = ModsDarkGlass.Text,
                trackColor = ModsDarkGlass.SurfaceRaised
            )
        }

        AndroidView(
            factory = { ctx ->
                WebView(ctx).apply {
                    settings.javaScriptEnabled = true
                    settings.domStorageEnabled = true
                    settings.loadsImagesAutomatically = true
                    settings.useWideViewPort = true
                    settings.loadWithOverviewMode = true
                    settings.builtInZoomControls = false
                    settings.displayZoomControls = false
                    settings.javaScriptCanOpenWindowsAutomatically = false
                    settings.setSupportMultipleWindows(false)
                    settings.cacheMode = WebSettings.LOAD_DEFAULT
                    setBackgroundColor(android.graphics.Color.BLACK)
                    CookieManager.getInstance().setAcceptCookie(true)
                    CookieManager.getInstance().setAcceptThirdPartyCookies(this, true)
                    webViewClient = object : WebViewClient() {
                        override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                            val scheme = request.url.scheme?.lowercase() ?: return true
                            return scheme != "https" && scheme != "http"
                        }
                        override fun onPageStarted(view: WebView, url: String, favicon: android.graphics.Bitmap?) {
                            pageProgress = 1
                            pageTitle = if (source == SOURCE_PLANET_MINECRAFT) "Planet Minecraft" else "Minecraft Inside"
                            canGoBack = view.canGoBack()
                            canGoForward = view.canGoForward()
                        }
                        override fun onPageFinished(view: WebView, url: String) {
                            pageProgress = 100
                            pageTitle = view.title?.takeIf { it.isNotBlank() }
                                ?: if (source == SOURCE_PLANET_MINECRAFT) "Planet Minecraft" else "Minecraft Inside"
                            canGoBack = view.canGoBack()
                            canGoForward = view.canGoForward()
                        }
                    }
                    webChromeClient = object : WebChromeClient() {
                        override fun onProgressChanged(view: WebView, newProgress: Int) {
                            pageProgress = newProgress
                            canGoBack = view.canGoBack()
                            canGoForward = view.canGoForward()
                        }
                    }
                    setDownloadListener { url, userAgent, contentDisposition, mimeType, _ ->
                        if (url?.startsWith("https://", ignoreCase = true) == true) {
                            latestDownloadCallback.value(
                                url,
                                userAgent.orEmpty(),
                                contentDisposition.orEmpty(),
                                mimeType.orEmpty(),
                                this.url.orEmpty()
                            )
                        }
                    }
                    tag = startUrl
                    loadUrl(startUrl)
                }.also { webView = it }
            },
            update = { view ->
                if (view.tag != startUrl) {
                    view.tag = startUrl
                    view.loadUrl(startUrl)
                }
                webView = view
            },
            modifier = Modifier.weight(1f).fillMaxWidth().clip(RoundedCornerShape(11.dp))
        )

        if (downloadStatus.isNotBlank()) {
            Text(downloadStatus, color = ModsDarkGlass.TextDim, fontSize = 11.sp,
                maxLines = 2, overflow = TextOverflow.Ellipsis)
        }
    }
}
'''

if "private object ModsDarkGlass" not in mods:
    insert_at = mods.find("data class ModCategoryItem")
    if insert_at < 0:
        raise SystemExit("Could not locate ModsScreen model declarations.")
    mods = mods[:insert_at] + helpers + "\n\n" + mods[insert_at:]

for imp in (
    "android.webkit.CookieManager",
    "android.webkit.URLUtil",
    "android.webkit.WebChromeClient",
    "android.webkit.WebResourceRequest",
    "android.webkit.WebSettings",
    "android.webkit.WebView",
    "android.webkit.WebViewClient",
    "androidx.compose.animation.animateContentSize",
    "androidx.compose.animation.animateColorAsState",
    "androidx.compose.animation.core.tween",
    "androidx.compose.ui.text.font.Font",
    "androidx.compose.ui.text.font.FontFamily",
    "androidx.compose.ui.viewinterop.AndroidView",
    "androidx.core.content.FileProvider",
    "kotlinx.coroutines.Dispatchers",
    "kotlinx.coroutines.withContext",
    "okhttp3.Request",
):
    mods = add_import(mods, imp)

mods = mods.replace("AmberUi.", "ModsDarkGlass.")
mods = mods.replace("NuxColors.", "ModsDarkGlass.")

root_anchor = '''        modifier = modifier
            .fillMaxSize()
            .padding(start = 14.dp, end = 14.dp, top = 12.dp, bottom = 10.dp)'''
root_replacement = '''        modifier = modifier
            .fillMaxSize()
            .background(ModsDarkGlass.Background)
            .animateContentSize(animationSpec = tween(220))
            .padding(start = 14.dp, end = 14.dp, top = 12.dp, bottom = 10.dp)'''
mods = once(mods, root_anchor, root_replacement, "Dark Glass 5 Mods background")

source_anchor = '''    val sourceLabel = if (isCurseForge) "CurseForge" else if (rustHorizon) "Horizon" else "Modrinth"'''
source_replacement = '''    val showCommunityWebSource = mainMode == "browse" && !rustInstance && !worldsTab &&
        (browseSource == SOURCE_PLANET_MINECRAFT || browseSource == SOURCE_MINECRAFT_INSIDE)
    val sourceLabel = when {
        browseSource == SOURCE_PLANET_MINECRAFT -> "Planet Minecraft"
        browseSource == SOURCE_MINECRAFT_INSIDE -> "Minecraft Inside"
        isCurseForge -> "CurseForge"
        rustHorizon -> "Horizon"
        else -> "Modrinth"
    }'''
mods = once(mods, source_anchor, source_replacement, "community catalog source state")

mods = once(
    mods,
    '''    fun performSearch(page: Int = 1) {
        if (ownContentMode) return
        val inst = selectedInstance ?: return''',
    '''    fun performSearch(page: Int = 1) {
        if (ownContentMode || showCommunityWebSource) return
        val inst = selectedInstance ?: return''',
    "prevent API searches while personal or community catalog is selected"
)
mods = once(
    mods,
    '''            if (mainMode == "browse") {
                performSearch(1)
            }''',
    '''            if (mainMode == "browse" && !showCommunityWebSource) {
                performSearch(1)
            } else if (showCommunityWebSource) {
                searchHits = emptyList()
                searchErrorMessage = null
                isSearching = false
            }''',
    "skip API requests for embedded catalogs"
)

mods = once(
    mods,
    '''                if (!rustInstance && !worldsTab) ModsSourcePill(
                    selectedSource = browseSource,
                    onSelect = { src ->
                        if (src != browseSource) {
                            if (src == NuxModManager.SOURCE_CURSEFORGE && !CurseForgeApi.isConfigured()) {
                                // Belum ada kunci API: minta pengguna mengisinya dulu
                                showKeyDialog = true
                            } else {
                                browseSource = src
                                selectedCategory = "Semua"
                                selectedSort = "relevance"
                                currentPage = 1
                            }
                        }
                    }
                )''',
    '''                if (!rustInstance && !worldsTab) ModsSourcePill(
                    selectedSource = browseSource,
                    onSelect = { src ->
                        if (src != browseSource) {
                            if (src == NuxModManager.SOURCE_CURSEFORGE && !CurseForgeApi.isConfigured()) {
                                showKeyDialog = true
                            } else {
                                browseSource = src
                                selectedCategory = "Semua"
                                selectedSort = "relevance"
                                currentPage = 1
                                searchErrorMessage = null
                                searchHits = emptyList()
                            }
                        }
                    }
                )''',
    "connect four catalog tabs"
)

# Replace the existing search widget without depending on its localized placeholder string.
search_pattern = re.compile(
    r'            AmberSearchPill\(\n[\s\S]*?modifier = Modifier\.weight\(1f\)\n            \)',
    re.MULTILINE
)
search_replacement = '''            if (showCommunityWebSource) {
                ModsSiteSearchHint(Modifier.weight(1f))
            } else {
                ModsDarkSearchField(
                    value = if (mainMode == "browse") browseQuery else installedSearch,
                    onValueChange = { if (mainMode == "browse") onQueryChanged(it) else installedSearch = it },
                    placeholder = if (mainMode == "browse") modsSearchPlaceholder(activeType) else "Поиск по " + installedItems.size + " файлам...",
                    modifier = Modifier.weight(1f)
                )
            }'''
mods, search_count = search_pattern.subn(lambda _: search_replacement, mods, count=1)
if search_count != 1:
    raise SystemExit("Could not replace the Mods search control with the Dark Glass search field.")

mods = once(
    mods,
    '''    Row(
        modifier = Modifier
            .height(48.dp)
            .clip(CircleShape)
            .amberGlass(CircleShape)
            .padding(horizontal = 4.dp),
        horizontalArrangement = Arrangement.spacedBy(4.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        ModsSourceChip(
            selected = selectedSource == NuxModManager.SOURCE_MODRINTH,''',
    '''    Row(
        modifier = Modifier
            .height(48.dp)
            .clip(RoundedCornerShape(14.dp))
            .background(ModsDarkGlass.Surface)
            .border(1.dp, ModsDarkGlass.Outline, RoundedCornerShape(14.dp))
            .horizontalScroll(rememberScrollState())
            .padding(horizontal = 4.dp),
        horizontalArrangement = Arrangement.spacedBy(4.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        ModsSourceChip(
            selected = selectedSource == NuxModManager.SOURCE_MODRINTH,''',
    "Dark Glass source container"
)
mods = once(
    mods,
    '''        ModsSourceChip(
            selected = selectedSource == NuxModManager.SOURCE_CURSEFORGE,
            iconRes = com.israadev.nuxlauncher.R.drawable.ic_source_curseforge,
            iconSize = 18.dp,
            label = "CurseForge",
            onClick = { onSelect(NuxModManager.SOURCE_CURSEFORGE) }
        )
    }
}''',
    '''        ModsSourceChip(
            selected = selectedSource == NuxModManager.SOURCE_CURSEFORGE,
            iconRes = com.israadev.nuxlauncher.R.drawable.ic_source_curseforge,
            iconSize = 18.dp,
            label = "CurseForge",
            onClick = { onSelect(NuxModManager.SOURCE_CURSEFORGE) }
        )
        ModsSourceChip(
            selected = selectedSource == SOURCE_PLANET_MINECRAFT,
            iconRes = null,
            iconSize = 0.dp,
            label = "Planet Minecraft",
            onClick = { onSelect(SOURCE_PLANET_MINECRAFT) }
        )
        ModsSourceChip(
            selected = selectedSource == SOURCE_MINECRAFT_INSIDE,
            iconRes = null,
            iconSize = 0.dp,
            label = "Minecraft Inside",
            onClick = { onSelect(SOURCE_MINECRAFT_INSIDE) }
        )
    }
}''',
    "Planet Minecraft and Minecraft Inside source chips"
)
mods = once(
    mods,
    '''            .height(40.dp)
            .clip(CircleShape)
            .then(
                if (selected) {
                    Modifier
                        .background(ModsDarkGlass.SurfaceRaised, CircleShape)
                        .border(1.dp, ModsDarkGlass.OutlineStrong, CircleShape)
                } else {
                    Modifier
                }
            )
            .clickable { onClick() }
            .padding(horizontal = 14.dp),''',
    '''            .height(40.dp)
            .clip(RoundedCornerShape(11.dp))
            .background(if (selected) ModsDarkGlass.SurfaceRaised else Color.Transparent)
            .border(1.dp, if (selected) ModsDarkGlass.OutlineStrong else Color.Transparent, RoundedCornerShape(11.dp))
            .clickable { onClick() }
            .padding(horizontal = 13.dp),''',
    "restyle selected Mods source chip"
)
mods = once(
    mods,
    '''            fontWeight = FontWeight.SemiBold,
            fontSize = 15.sp,
            maxLines = 1''',
    '''            fontFamily = ModsBaloo2,
            fontWeight = FontWeight.Bold,
            fontSize = 14.sp,
            maxLines = 1''',
    "Baloo 2 source tab labels"
)
mods = once(
    mods,
    '''                    AmberSideItem(
                        icon = typeIcon,
                        label = typeLabel,
                        selected = activeType == typeId,''',
    '''                    ModsDarkSideItem(
                        icon = typeIcon,
                        label = typeLabel,
                        selected = activeType == typeId,''',
    "Dark Glass left category navigation"
)

state_anchor = '''    var showKeyDialog by remember { mutableStateOf(false) }
    var keyProblem by remember { mutableStateOf(false) }'''
state_replacement = '''    var showKeyDialog by remember { mutableStateOf(false) }
    var keyProblem by remember { mutableStateOf(false) }
    var webDownloadBusy by remember { mutableStateOf(false) }
    var webDownloadStatus by remember { mutableStateOf("") }'''
mods = once(mods, state_anchor, state_replacement, "embedded download state")

right_column = '''            Column(
                modifier = Modifier
                    .weight(1f)
                    .fillMaxHeight()
            ) {'''
right_pos = mods.find(right_column)
if right_pos < 0:
    raise SystemExit("Could not find the right-hand Mods workspace.")
right_open = mods.find("{", right_pos)
right_close = matching_brace(mods, right_open)
right_body = mods[right_open + 1:right_close]
if "ModsCommunityWebPanel(" not in right_body:
    web_body = r'''
                if (showCommunityWebSource) {
                    ModsCommunityWebPanel(
                        source = browseSource,
                        itemType = activeType,
                        downloadStatus = webDownloadStatus,
                        modifier = Modifier.fillMaxSize(),
                        onDownloadStart = { downloadUrl, userAgent, contentDisposition, mimeType, sourcePageUrl ->
                            val instance = selectedInstance
                            if (instance == null) {
                                Toast.makeText(context, "Сначала выбери Minecraft instance.", Toast.LENGTH_LONG).show()
                            } else if (!webDownloadBusy) {
                                val targetType = activeType
                                val targetWorld = if (targetType == "datapacks") selectedWorld else null
                                webDownloadBusy = true
                                webDownloadStatus = "Скачивание файла с сайта..."
                                scope.launch {
                                    var downloadedFile: File? = null
                                    try {
                                        if (!downloadUrl.startsWith("https://", ignoreCase = true)) {
                                            throw IllegalArgumentException("Для загрузки разрешены только защищённые HTTPS-ссылки.")
                                        }
                                        val guessed = URLUtil.guessFileName(downloadUrl, contentDisposition, mimeType)
                                        val safeName = File(guessed).name
                                            .replace(Regex("[^A-Za-z0-9._ -]"), "_")
                                            .take(120)
                                        if (safeName.isBlank() || !isValidExtensionForType(targetType, safeName, rustInstance, starlingInstance)) {
                                            throw IllegalArgumentException(
                                                "Файл не подходит для раздела " + modsTypeShortLabel(targetType) +
                                                    ". Поддерживаемый формат: " + getAllowedExtensionLabel(targetType, rustInstance, starlingInstance)
                                            )
                                        }
                                        val cookie = CookieManager.getInstance().getCookie(downloadUrl).orEmpty()
                                        val file = withContext(Dispatchers.IO) {
                                            val folder = context.getExternalFilesDir("mods-downloads")
                                                ?: throw java.io.IOException("Недоступна папка загрузок клиента.")
                                            if (!folder.exists() && !folder.mkdirs()) {
                                                throw java.io.IOException("Не удалось создать папку загрузок.")
                                            }
                                            val finalFile = File(folder, System.currentTimeMillis().toString() + "_" + safeName)
                                            val partFile = File(folder, finalFile.name + ".part")
                                            val requestBuilder = Request.Builder()
                                                .url(downloadUrl)
                                                .header("User-Agent", userAgent.ifBlank { NuxModManager.USER_AGENT })
                                                .header("Referer", sourcePageUrl)
                                                .header("Accept", "*/*")
                                            if (cookie.isNotBlank()) requestBuilder.header("Cookie", cookie)
                                            NuxModManager.httpClient.newCall(requestBuilder.build()).execute().use { response ->
                                                if (!response.isSuccessful) throw java.io.IOException("Сайт вернул HTTP " + response.code + ".")
                                                val body = response.body ?: throw java.io.IOException("Сайт не передал файл.")
                                                if (body.contentLength() > 512L * 1024L * 1024L) {
                                                    throw java.io.IOException("Размер файла превышает лимит 512 МБ.")
                                                }
                                                body.byteStream().use { input ->
                                                    partFile.outputStream().use { output ->
                                                        val buffer = ByteArray(64 * 1024)
                                                        var total = 0L
                                                        while (true) {
                                                            val count = input.read(buffer)
                                                            if (count < 0) break
                                                            total += count
                                                            if (total > 512L * 1024L * 1024L) {
                                                                throw java.io.IOException("Размер файла превышает лимит 512 МБ.")
                                                            }
                                                            output.write(buffer, 0, count)
                                                        }
                                                    }
                                                }
                                            }
                                            if (!partFile.renameTo(finalFile)) {
                                                partFile.delete()
                                                throw java.io.IOException("Не удалось сохранить загруженный файл.")
                                            }
                                            finalFile
                                        }
                                        downloadedFile = file
                                        webDownloadStatus = "Файл загружен. Устанавливаю в выбранный instance..."
                                        val contentUri = FileProvider.getUriForFile(
                                            context,
                                            context.packageName + ".provider",
                                            file
                                        )
                                        val result = NuxModManager.importLocalFile(
                                            context = context,
                                            instance = instance,
                                            itemType = targetType,
                                            uri = contentUri,
                                            worldName = targetWorld
                                        )
                                        if (result.isSuccess) {
                                            Toast.makeText(context, "Установлено: " + (result.getOrNull() ?: safeName), Toast.LENGTH_LONG).show()
                                            reloadInstalled()
                                        } else {
                                            throw result.exceptionOrNull() ?: java.io.IOException("Не удалось установить файл.")
                                        }
                                    } catch (error: Exception) {
                                        Toast.makeText(context, error.message ?: "Не удалось скачать или установить файл.", Toast.LENGTH_LONG).show()
                                    } finally {
                                        withContext(Dispatchers.IO) { downloadedFile?.delete() }
                                        webDownloadBusy = false
                                        webDownloadStatus = ""
                                    }
                                }
                            } else {
                                Toast.makeText(context, "Дождись завершения текущей загрузки.", Toast.LENGTH_SHORT).show()
                            }
                        }
                    )
                } else {
''' + right_body + r'''
                }
'''
    mods = mods[:right_open + 1] + "\n" + web_body + mods[right_close:]

mods = mods.replace(
    'AmberPillButton(text = "Tambah", icon = Icons.Outlined.Add, onClick = onAdd)',
    'ModsDarkGlassButton(text = "Добавить", icon = Icons.Outlined.Add, onClick = onAdd)'
)
mods = mods.replace(
    'AmberPillButton(text = "Impor", icon = Icons.Outlined.FileUpload, filled = false, onClick = onImport)',
    'ModsDarkGlassButton(text = "Импорт", icon = Icons.Outlined.FileUpload, filled = false, onClick = onImport)'
)
mods = once(
    mods,
    '''                AmberPillButton(text = actionLabel, onClick = onAction)''',
    '''                ModsDarkGlassButton(text = actionLabel, onClick = onAction)''',
    "Mods empty-state action style"
)
mods = once(
    mods,
    '''            AmberPillButton(
                text = "Terpasang",
                icon = Icons.Outlined.Check,
                filled = false,
                onClick = onOpen
            )''',
    '''            ModsDarkGlassButton(
                text = "Установлено",
                icon = Icons.Outlined.Check,
                filled = false,
                onClick = onOpen
            )''',
    "Mods installed-state action style"
)
mods = once(
    mods,
    '''            AmberPillButton(
                text = if (hit.projectType == "modpack") "Pasang pack" else "Pasang",
                onClick = onInstall
            )''',
    '''            ModsDarkGlassButton(
                text = if (hit.projectType == "modpack") "Установить сборку" else "Установить",
                onClick = onInstall
            )''',
    "Mods result install action style"
)

required = (
    "private object ModsDarkGlass",
    "SOURCE_PLANET_MINECRAFT",
    "SOURCE_MINECRAFT_INSIDE",
    'label = "Planet Minecraft"',
    'label = "Minecraft Inside"',
    "AndroidView(",
    "WebViewClient()",
    "setDownloadListener",
    "FileProvider.getUriForFile",
    "NuxModManager.importLocalFile(",
    "fontFamily = ModsBaloo2",
    "Color(0xFF050505)",
    "Color(0xFF141414)",
    "Color(0xFF292929)",
    "Color(0xFFBDBDBD)"
)
for token in required:
    if token not in mods:
        raise SystemExit("Mods Dark Glass/WebView integration is incomplete: " + token)
if mods.count("private fun ModsCommunityWebPanel(") != 1:
    raise SystemExit("Expected exactly one embedded community WebView panel.")
if "showCommunityWebSource" not in mods:
    raise SystemExit("Community catalog source state is missing.")
write(mods_rel, mods)

print("BL-Client 1.0.36: Dark Glass 5 Mods UI, four catalogs, embedded Planet Minecraft/Minecraft Inside, website downloads routed to native installer, Baloo 2 font and corrected APK version metadata.")
