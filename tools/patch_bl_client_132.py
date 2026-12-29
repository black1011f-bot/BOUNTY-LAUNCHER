#!/usr/bin/env python3
"""BL-Client 1.0.31: home-screen Dark Glass styling and font setup."""
from pathlib import Path
from urllib.request import Request, urlopen
import time

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = JAVA / rel
    if not path.is_file():
        raise SystemExit("Required BL-CLIENT source is missing: " + str(path))
    return path.read_text(encoding="utf-8")

def write(rel: str, data: str) -> None:
    path = JAVA / rel
    path.write_text(data, encoding="utf-8")

def once(src: str, old: str, new: str, label: str) -> str:
    if new in src:
        return src
    count = src.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one source anchor, found {count}")
    return src.replace(old, new, 1)

def urlopen_retry(request, timeout=45):
    """Retry temporary GitHub raw-content CDN errors such as HTTP 503."""
    last_error = None
    for attempt in range(7):
        try:
            return urlopen(request, timeout=timeout)
        except Exception as exc:
            last_error = exc
            if attempt < 6:
                time.sleep(min(2 ** (attempt + 1), 16))
    raise last_error


# Download the two open-licensed Google Fonts into Android's resource directory.
font_dir = APP / "src/main/res/font"
font_dir.mkdir(parents=True, exist_ok=True)
fonts = {
    "bl_baloo2.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/baloo2/Baloo2%5Bwght%5D.ttf",
    "bl_nunito.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/nunito/Nunito%5Bwght%5D.ttf",
}
for filename, url in fonts.items():
    target = font_dir / filename
    if not target.is_file() or target.stat().st_size < 20000:
        request = Request(url, headers={"User-Agent": "BL-Client-Android-Build/1.0.31"})
        with urlopen_retry(request, timeout=45) as response:
            data = response.read()
        if len(data) < 20000 or not data.startswith(b"\x00\x01\x00\x00"):
            raise SystemExit("Downloaded font failed validation: " + filename)
        target.write_bytes(data)

# Dark Glass shared design system. FontFamily keeps Baloo 2 first and Nunito as
# the next font family for glyph fallback, including Cyrillic.
design_rel = "ui/screens/BLDesignSystem.kt"
design = read(design_rel)
design = design.replace(
    "private val BLOnest = FontFamily(Font(com.israadev.nuxlauncher.R.font.bl_onest))",
    """private val BLBrandFonts = FontFamily(
    Font(com.israadev.nuxlauncher.R.font.bl_baloo2),
    Font(com.israadev.nuxlauncher.R.font.bl_nunito)
)"""
)
if "BLBrandFonts" not in design:
    raise SystemExit("Could not replace the old BL-Client font family.")
design = design.replace("LocalTextStyle.current.copy(fontFamily = BLOnest)", "LocalTextStyle.current.copy(fontFamily = BLBrandFonts)")
design = design.replace(
    """    val top = if (selected) 0.19f else 0.12f
    val edge = if (selected) 0.48f else 0.34f""",
    """    val top = if (selected) 0.98f else 0.94f
    val edge = if (selected) 0.62f else 0.42f"""
)
design = design.replace(
    """                    Color.White.copy(alpha = top),
                    Color.White.copy(alpha = 0.045f),
                    Color(0xFF090B0F).copy(alpha = 0.78f)""",
    """                    Color(0xFF141414).copy(alpha = top),
                    Color(0xFF141414).copy(alpha = 0.97f),
                    Color(0xFF292929).copy(alpha = 0.96f)"""
)
design = design.replace(
    """                    Color.White.copy(alpha = edge),
                    Color.White.copy(alpha = 0.10f),
                    Color.White.copy(alpha = 0.24f)""",
    """                    Color(0xFFBDBDBD).copy(alpha = edge),
                    Color(0xFFBDBDBD).copy(alpha = 0.22f),
                    Color(0xFFBDBDBD).copy(alpha = 0.40f)"""
)
design = design.replace("Color(0xFFADB6C1)", "Color(0xFFBDBDBD)")
design = design.replace("Color(0xFFF4F6F8)", "Color(0xFFFFFFFF)")
write(design_rel, design)

# Keep the existing home layout and backgrounds intact. Add the repair entry above
# the current Play/Mods row; until the repair engine is connected, explain that
# clearly rather than pretending that a repair has run.
home_rel = "ui/screens/BLHomeScene.kt"
home = read(home_rel)
if "import androidx.compose.material3.AlertDialog" not in home:
    home = home.replace(
        "import androidx.compose.material3.Surface\n",
        "import androidx.compose.material3.Surface\nimport androidx.compose.material3.AlertDialog\nimport androidx.compose.material3.TextButton\n",
        1
    )
if ".verticalScroll(homeScrollState)" not in home:
    if "import androidx.compose.material3.AlertDialog" not in home:
        home = home.replace(
            "import androidx.compose.material3.Surface\n",
            "import androidx.compose.material3.Surface\nimport androidx.compose.material3.AlertDialog\nimport androidx.compose.material3.TextButton\n",
            1
        )
    home = once(
        home,
        "    val guideController = LocalBLGuideController.current",
        "    val guideController = LocalBLGuideController.current\n    var showRepairInfo by remember { mutableStateOf(false) }",
        "add repair information dialog state"
    )
old_actions = """        // Две основные кнопки стоят в нижней левой части поверх фона.
        Row(
            modifier = Modifier
                .align(Alignment.BottomStart)
                .fillMaxWidth(0.54f)
                .padding(start = 20.dp, bottom = 19.dp)
                .onGloballyPositioned { guideController?.capture("play", it.boundsInRoot()) },
            horizontalArrangement = Arrangement.spacedBy(10.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            HomeGlassButton(
                label = "Играть",
                modifier = Modifier.weight(0.86f),
                primary = true,
                enabled = instance != null && !legacyBuild,
                onClick = onPlay
            )
            HomeGlassButton(
                label = "Моды и текстурпаки",
                modifier = Modifier.weight(1.35f)
                    .onGloballyPositioned { guideController?.capture("mods", it.boundsInRoot()) },
                onClick = { onNavigate("mods") }
            )
        }

        guideController?.let { BLSpotlightGuideOverlay(it) }"""
new_actions = """        // Existing Play and Mods controls retain their original order, weights and bottom position.
        Column(
            modifier = Modifier
                .align(Alignment.BottomStart)
                .fillMaxWidth(0.54f)
                .padding(start = 20.dp, bottom = 19.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
            horizontalAlignment = Alignment.Start
        ) {
            HomeGlassButton(
                label = "Восстановить игру",
                modifier = Modifier.fillMaxWidth(),
                onClick = { showRepairInfo = true }
            )
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .onGloballyPositioned { guideController?.capture("play", it.boundsInRoot()) },
                horizontalArrangement = Arrangement.spacedBy(10.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                HomeGlassButton(
                    label = "Играть",
                    modifier = Modifier.weight(0.86f),
                    primary = true,
                    enabled = instance != null && !legacyBuild,
                    onClick = onPlay
                )
                HomeGlassButton(
                    label = "Моды и текстурпаки",
                    modifier = Modifier.weight(1.35f)
                        .onGloballyPositioned { guideController?.capture("mods", it.boundsInRoot()) },
                    onClick = { onNavigate("mods") }
                )
            }
        }

        if (showRepairInfo) {
            AlertDialog(
                onDismissRequest = { showRepairInfo = false },
                title = { Text("Восстановить игру", color = Color.White, fontWeight = FontWeight.Bold) },
                text = {
                    Text(
                        "Кнопка уже добавлена в интерфейс. Безопасная проверка и восстановление файлов ещё не подключены; сейчас файлы игры не изменяются.",
                        color = Color(0xFFBDBDBD)
                    )
                },
                confirmButton = {
                    TextButton(onClick = { showRepairInfo = false }) {
                        Text("Понятно", color = Color.White)
                    }
                },
                containerColor = Color(0xFF141414),
                titleContentColor = Color.White,
                textContentColor = Color(0xFFBDBDBD)
            )
        }

        guideController?.let { BLSpotlightGuideOverlay(it) }"""
if old_actions in home:
    home = once(home, old_actions, new_actions, "insert restore button without moving existing actions")
elif ".verticalScroll(homeScrollState)" in home and "onClick = onPlay" in home:
    print("New scroll-aware BOUNTY Home detected; preserving its Play/Mods glass layout.")
else:
    raise SystemExit("Neither the legacy Home action row nor redesigned BOUNTY Home was found.")
# Restyle the existing button surface without changing its size or placement.
home = home.replace(
    "color = if (primary) Color.White else Color.Black.copy(alpha = if (enabled) 0.31f else 0.18f),",
    "color = if (primary) Color(0xFFFFFFFF) else Color(0xFF141414).copy(alpha = if (enabled) 0.98f else 0.55f),"
)
home = home.replace(
    "if (primary) Color.White else Color.White.copy(alpha = if (enabled) 0.62f else 0.24f)",
    "if (primary) Color(0xFFBDBDBD) else Color(0xFFBDBDBD).copy(alpha = if (enabled) 0.62f else 0.24f)"
)
home = home.replace(
    "listOf(Color.White.copy(alpha = 0.17f), Color.White.copy(alpha = 0.045f))",
    "listOf(Color(0xFF292929), Color(0xFF141414))"
)
home = home.replace(
    "color = if (primary) Color(0xFF101114) else Color.White.copy(alpha = if (enabled) 1f else 0.55f),",
    "color = if (primary) Color(0xFF050505) else Color.White.copy(alpha = if (enabled) 1f else 0.55f),"
)
write(home_rel, home)

# Navigation menu palette follows the translucent glass brief. Keep the existing
# cool blue-gray alpha surface instead of replacing it with an almost opaque black plate.
chrome_rel = "ui/screens/BLLauncherChrome.kt"
chrome = read(chrome_rel)
chrome = chrome.replace(
    "private val BLNavBlack = Color(0xA610151B)",
    "private val BLNavBlack = Color(0xA64A6078)"
)
if "private val BLNavBlack = Color(0xA64A6078)" not in chrome:
    raise SystemExit("Could not establish the translucent navigation surface.")
# Preserve the existing translucent selected-row and line colors.
if "private val BLNavSurface = Color(0x6B6A88A8)" not in chrome:
    raise SystemExit("Translucent navigation selection surface is missing.")
write(chrome_rel, chrome)

# Hard checks: keep the current BOUNTY home layout, but do not require a static image.
# The shared 1.1.0 anime video is owned by DashboardScreen and stays behind all pages.
if "BoxWithConstraints" not in home:
    raise SystemExit("Home root container was unexpectedly changed.")
if "painterResource(com.israadev.nuxlauncher.R.drawable.bl_home_background)" in home:
    raise SystemExit("A legacy static home wallpaper would cover the shared video background.")
if ".verticalScroll(homeScrollState)" in home:
    required_home_actions = ('label = "Играть"', 'label = "Моды и текстурпаки"', '.blLiquidGlass(shape, selected = primary)')
else:
    required_home_actions = ('label = "Восстановить игру"', 'label = "Играть"', 'label = "Моды и текстурпаки"')
for required in required_home_actions:
    if required not in home:
        raise SystemExit("One or more home actions are missing: " + required)
if "BLNavBlack = Color(0xA64A6078)" not in chrome:
    raise SystemExit("Translucent navigation palette was not applied.")
print("BOUNTY CLIENT: legacy styling and translucent navigation applied without replacing the redesigned scroll-aware Home layout.")
