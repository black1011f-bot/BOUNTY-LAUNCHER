#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0: Liquid Glass welcome splash and first-run greeting."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
SOURCE = ROOT / "BL-CLIENT-ANDROID/BLLaunchExperience.kt"
GENERATED = JAVA / "ui/screens/BLLaunchExperience.kt"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit("Required welcome source is missing: " + str(path))
    return path.read_text(encoding="utf-8")


def write(path: Path, source: str) -> None:
    path.write_text(source, encoding="utf-8")


def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)


def add_import(source: str, package: str) -> str:
    line = "import " + package
    if line not in source:
        first = source.find("\n")
        if first < 0:
            raise SystemExit("Invalid Kotlin package declaration: " + package)
        source = source[:first + 1] + "\n" + line + "\n" + source[first + 1:]
    return source


PRIMARY_IMAGE = """        Image(
            painter = painterResource(com.israadev.nuxlauncher.R.drawable.bounty_background_primary),
            contentDescription = null,
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize()
        )
"""

# ---------------------------------------------------------------------------
# 1. Keep the primary user wallpaper as the only welcome image.
# patch168 temporarily adds a secondary-photo cross-fade to the source file;
# patch169 used to remove it only from the generated copy. Clean both copies
# here before validating so repeated migration runs remain deterministic.
source = require(SOURCE)
if "R.drawable.bounty_background_primary" not in source:
    source = once(
        source,
        """    Box(Modifier.fillMaxSize()) {
        // Аниме-видео уже рисуется общим слоем DashboardScreen ниже заставки.""",
        """    Box(Modifier.fillMaxSize()) {
""" + PRIMARY_IMAGE + """        // Основные обои BOUNTY остаются единственным фоном приветствия.""",
        "install the user's primary welcome wallpaper"
    )

secondary_state = """    var secondaryWallpaperVisible by remember { mutableStateOf(false) }
    val secondaryWallpaperAlpha by animateFloatAsState(
        targetValue = if (secondaryWallpaperVisible) 0.34f else 0.12f,
        animationSpec = tween(4200, easing = FastOutSlowInEasing),
        label = "bounty-secondary-wallpaper-crossfade"
    )
    LaunchedEffect(Unit) {
        while (true) {
            delay(4200)
            secondaryWallpaperVisible = !secondaryWallpaperVisible
        }
    }
"""
secondary_image = """        Image(
            painter = painterResource(com.israadev.nuxlauncher.R.drawable.bounty_background_secondary),
            contentDescription = null,
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize()
                .graphicsLayer(alpha = secondaryWallpaperAlpha)
                .blur(18.dp)
        )
"""
if "secondaryWallpaperAlpha" in source:
    source = once(source, secondary_state, "", "remove welcome source cross-fade state")
    source = once(source, secondary_image, "", "remove welcome source second-photo overlay")
elif "R.drawable.bounty_background_secondary" in source:
    raise SystemExit("Welcome source contains an unrecognized second-photo overlay.")
source = source.replace("import androidx.compose.ui.draw.blur\\n", "")
source = source.replace("import androidx.compose.ui.graphics.graphicsLayer\\n", "")
if "R.drawable.bounty_background_primary" not in source:
    raise SystemExit("The primary user wallpaper is missing from the welcome source.")
if "secondaryWallpaperAlpha" in source or "R.drawable.bounty_background_secondary" in source:
    raise SystemExit("The welcome source must use only the primary wallpaper.")
write(SOURCE, source)

# ---------------------------------------------------------------------------
# 2. Apply the same reflection-animated glass material to the generated splash.
splash = require(GENERATED)
for package in (
    "androidx.compose.ui.draw.blur",
    "androidx.compose.ui.draw.scale",
):
    splash = add_import(splash, package)

splash = once(
    splash,
    "@Composable\nprivate fun BLIntroSplash() {",
    "@Composable\nprivate fun BLIntroSplash() = BLAccountTheme {",
    "welcome splash reflection theme"
)
if "R.drawable.bounty_background_primary" not in splash:
    raise SystemExit("The primary user wallpaper is missing from the generated welcome screen.")
splash = once(
    splash,
    PRIMARY_IMAGE,
    """        Image(
            painter = painterResource(com.israadev.nuxlauncher.R.drawable.bounty_background_primary),
            contentDescription = null,
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize().scale(1.06f).blur(22.dp)
        )
""",
    "blur the primary user wallpaper beneath the welcome glass"
)
splash = once(
    splash,
    ".blLiquidGlass(RoundedCornerShape(30.dp), selected = true)",
    ".blAccountGlass(RoundedCornerShape(30.dp))",
    "welcome main frosted-glass card"
)
splash = splash.replace(
    """Modifier.fillMaxWidth().height(5.dp).clip(CircleShape)
                    .background(Color.White.copy(alpha = 0.22f))""",
    """Modifier.fillMaxWidth().height(5.dp)
                    .blAccountGlass(CircleShape, nested = true)"""
)
splash = splash.replace(
    "listOf(Color(0xFFB9C7D8), Color.White)",
    "listOf(Color(0xFF78D7FF), Color.White, Color(0xFFB6EEFF))"
)
splash = once(
    splash,
    """            Modifier.align(Alignment.BottomCenter).padding(bottom = 22.dp),""",
    """            Modifier.align(Alignment.BottomCenter)
                .blAccountGlass(CircleShape, nested = true)
                .padding(horizontal = 14.dp, vertical = 6.dp)
                .padding(bottom = 22.dp),""",
    "welcome footer glass capsule"
)
if "private fun BLIntroSplash() = BLAccountTheme {" not in splash or ".blAccountGlass(RoundedCornerShape(30.dp))" not in splash:
    raise SystemExit("Welcome splash did not receive the animated glass theme.")

# ---------------------------------------------------------------------------
# 3. Restyle the first-visit greeting/tutorial as a frosted full-screen sheet.
splash = add_import(splash, "android.os.Build")
splash = add_import(splash, "android.view.WindowManager")
splash = add_import(splash, "androidx.compose.ui.platform.LocalView")
splash = add_import(splash, "androidx.compose.ui.window.DialogWindowProvider")
splash = add_import(splash, "com.israadev.nuxlauncher.ui.theme.LocalGlassBackdrop")
splash = once(
    splash,
    "@Composable\nfun BLGuideDialog(onDismiss: () -> Unit) {",
    "@Composable\nfun BLGuideDialog(onDismiss: () -> Unit) = BLAccountTheme {",
    "first-run greeting reflection theme"
)
splash = once(
    splash,
    """    val complete = { onDismiss() }
    BackHandler(enabled = pageIndex > 0) { pageIndex-- }

    Dialog(onDismissRequest = complete, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        Box(Modifier.fillMaxSize().background(Color(0x3D0A1420))) {""",
    """    val complete = { onDismiss() }
    val sharedBackdrop = LocalGlassBackdrop.current
    BackHandler(enabled = pageIndex > 0) { pageIndex-- }

    Dialog(onDismissRequest = complete, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        val dialogView = LocalView.current
        SideEffect {
            val window = (dialogView.parent as? DialogWindowProvider)?.window
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S && window != null) {
                window.addFlags(WindowManager.LayoutParams.FLAG_BLUR_BEHIND)
                window.setBackgroundBlurRadius(34)
            }
        }
        CompositionLocalProvider(LocalGlassBackdrop provides sharedBackdrop) {
        Box(Modifier.fillMaxSize().background(Color(0x88101826))) {""",
    "first-run dialog frosted backdrop blur"
)
splash = once(
    splash,
    """            Column(Modifier.fillMaxSize().padding(horizontal = 20.dp, vertical = 18.dp)) {""",
    """            Column(
                Modifier.fillMaxSize()
                    .padding(12.dp)
                    .clip(RoundedCornerShape(28.dp))
                    .blAccountGlass(RoundedCornerShape(28.dp))
                    .padding(horizontal = 20.dp, vertical = 18.dp)
            ) {""",
    "first-run greeting glass sheet"
)
splash = splash.replace(
    """.background(if (index <= pageIndex) Color.White else Color.White.copy(alpha = 0.20f))""",
    """.background(if (index <= pageIndex) Color(0xFFBDEBFF) else Color.White.copy(alpha = 0.14f))"""
)
# Give all three tutorial actions the same glass hit surface; callbacks stay unchanged.
splash = once(
    splash,
    """                    OutlinedButton(
                        onClick = complete,
                        shape = RoundedCornerShape(12.dp),""",
    """                    OutlinedButton(
                        onClick = complete,
                        modifier = Modifier.blAccountGlass(RoundedCornerShape(12.dp), nested = true),
                        shape = RoundedCornerShape(12.dp),""",
    "tutorial skip button glass"
)
splash = once(
    splash,
    """                            OutlinedButton(
                                onClick = { pageIndex-- },
                                shape = RoundedCornerShape(12.dp),""",
    """                            OutlinedButton(
                                onClick = { pageIndex-- },
                                modifier = Modifier.blAccountGlass(RoundedCornerShape(12.dp), nested = true),
                                shape = RoundedCornerShape(12.dp),""",
    "tutorial back button glass"
)
splash = once(
    splash,
    """                        OutlinedButton(
                            onClick = { if (pageIndex < pages.lastIndex) pageIndex++ else complete() },
                            shape = RoundedCornerShape(12.dp),""",
    """                        OutlinedButton(
                            onClick = { if (pageIndex < pages.lastIndex) pageIndex++ else complete() },
                            modifier = Modifier.blAccountGlass(RoundedCornerShape(12.dp), nested = true),
                            shape = RoundedCornerShape(12.dp),""",
    "tutorial continue button glass"
)
splash = splash.replace(
    "containerColor = Color(0x5520242A), contentColor = Color.White",
    "containerColor = Color.Transparent, contentColor = Color.White"
)
splash = splash.replace(
    "containerColor = Color.White.copy(alpha = 0.10f),",
    "containerColor = Color.Transparent,"
)
# The final page action remains translucent, cool and readable.
splash = splash.replace(
    "colors = ButtonDefaults.outlinedButtonColors(contentColor = Color.White)",
    "colors = ButtonDefaults.outlinedButtonColors(containerColor = Color.Transparent, contentColor = Color.White)"
)
# Close the CompositionLocalProvider opened around the Dialog's content.
tail = "\n            }\n        }\n    }\n}"
trailing_newline = "\n" if splash.endswith("\n") else ""
if trailing_newline:
    splash = splash[:-1]
if not splash.endswith(tail):
    raise SystemExit("Could not close the first-run greeting glass composition safely.")
splash = splash[:-len(tail)] + "\n            }\n        }\n        }\n    }\n}" + trailing_newline

for token in (
    "private fun BLIntroSplash() = BLAccountTheme {",
    "fun BLGuideDialog(onDismiss: () -> Unit) = BLAccountTheme {",
    "window.setBackgroundBlurRadius(34)",
    "LocalGlassBackdrop provides sharedBackdrop",
    ".blAccountGlass(RoundedCornerShape(28.dp))",
    "modifier = Modifier.blAccountGlass(RoundedCornerShape(12.dp), nested = true)",
    "R.drawable.bounty_background_primary",
):
    if token not in splash:
        raise SystemExit("Welcome Liquid Glass integration is missing: " + token)
if "R.drawable.bounty_background_secondary" in splash:
    raise SystemExit("The welcome greeting must use only the primary wallpaper.")
write(GENERATED, splash)

print("BOUNTY CLIENT 1.2.0: splash and first-run greeting use the primary user wallpaper, animated reflections, frosted glass cards, real blur and glass navigation actions.")
print("Startup sound, splash timing, first-run state, tutorial pages, back/skip/continue callbacks and completion persistence remain unchanged.")
