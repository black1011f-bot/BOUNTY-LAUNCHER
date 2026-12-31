#!/usr/bin/env python3
"""Finalize the user-visible New World Craft (NWC) Android branding for 1.2.02."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java"
RES = APP / "src/main/res"
STRINGS_FILES = sorted(p for p in RES.rglob("strings.xml") if re.search(r'<string\s+name="app_name"', p.read_text(encoding="utf-8")))
MANIFEST = APP / "src/main/AndroidManifest.xml"

if not APP.is_dir() or not JAVA.is_dir() or not RES.is_dir():
    raise SystemExit("Android app source/resources are missing before NWC branding.")

# Keep the existing applicationId and internal Kotlin package names so 1.2.02
# stays compatible with the launcher installation/update channel. Change only
# human-visible string literals and Android labels.
REPLACEMENTS = (
    ("BOUNTY CLIENT  •  ARM64", "NWC  •  ARM64"),
    ("BOUNTY CLIENT • ARM64", "NWC • ARM64"),
    ("BOUNTY LAUNCHER  •  ARM64", "NWC  •  ARM64"),
    ("BOUNTY LAUNCHER • ARM64", "NWC • ARM64"),
    ("BOUNTY CLIENT", "NEW WORLD CRAFT"),
    ("BOUNTY LAUNCHER", "NEW WORLD CRAFT"),
    ("BOUNTY Launcher", "New World Craft"),
    ("BOUNTY Client", "New World Craft"),
    ("Bounty Client", "New World Craft"),
    ("Bounty Launcher", "New World Craft"),
    ("AmberLauncher", "New World Craft"),
    ("BL-Client", "NWC"),
    ("CLIENT  /  MINECRAFT JAVA", "NEW WORLD CRAFT  /  MINECRAFT JAVA"),
    ("CLIENT / MINECRAFT JAVA", "NEW WORLD CRAFT / MINECRAFT JAVA"),
    ("LAUNCHER  /  MINECRAFT JAVA", "NEW WORLD CRAFT  /  MINECRAFT JAVA"),
    ("LAUNCHER / MINECRAFT JAVA", "NEW WORLD CRAFT / MINECRAFT JAVA"),
)

def rewrite_visible_text(value: str) -> str:
    for old, new in REPLACEMENTS:
        value = value.replace(old, new)
    # Replace the standalone legacy word, never internal keys such as BOUNTY_CLIENT.
    value = re.sub(r"\bBOUNTY\b", "NWC", value)
    # Use the compact brand on narrow status/footer labels.
    value = value.replace("NEW WORLD CRAFT  •  ARM64", "NWC  •  ARM64")
    value = value.replace("NEW WORLD CRAFT • ARM64", "NWC • ARM64")
    return value

def kotlin_literal(match: re.Match[str]) -> str:
    token = match.group(0)
    return '"' + rewrite_visible_text(token[1:-1]) + '"'

changed_files = []
for path in JAVA.rglob("*.kt"):
    source = path.read_text(encoding="utf-8")
    updated = re.sub(r'"(?:\\.|[^"\\])*"', kotlin_literal, source)
    if updated != source:
        path.write_text(updated, encoding="utf-8")
        changed_files.append(str(path.relative_to(ROOT)))

for path in RES.rglob("*.xml"):
    source = path.read_text(encoding="utf-8")
    updated = rewrite_visible_text(source)
    if updated != source:
        path.write_text(updated, encoding="utf-8")
        changed_files.append(str(path.relative_to(ROOT)))

if not STRINGS_FILES:
    raise SystemExit("No Android strings.xml files were found.")
for path in STRINGS_FILES:
    source = path.read_text(encoding="utf-8")
    app_name = re.compile(r'(<string\s+name="app_name"[^>]*>).*?(</string>)', re.DOTALL)
    updated, count = app_name.subn(r"\g<1>New World Craft\g<2>", source, count=1)
    if count != 1:
        raise SystemExit(f"Expected one app_name resource in {path}, found {count}.")
    if not re.search(r'<string\s+name="app_short_name"[^>]*>', updated):
        updated = updated.replace(
            "</resources>",
            '    <string name="app_short_name">NWC</string>\n</resources>'
        )
    else:
        updated = re.sub(
            r'(<string\s+name="app_short_name"[^>]*>).*?(</string>)',
            r"\g<1>NWC\g<2>",
            updated,
            count=1,
            flags=re.DOTALL,
        )
    path.write_text(updated, encoding="utf-8")

if not MANIFEST.is_file():
    raise SystemExit("AndroidManifest.xml is missing.")
manifest = MANIFEST.read_text(encoding="utf-8")
manifest = rewrite_visible_text(manifest)
# Ensure all secondary launcher shortcuts shown by Android's file picker use NWC.
MANIFEST.write_text(manifest, encoding="utf-8")

# Verify application label, short form, manifest labels, and user-visible Kotlin
# literals before Gradle packages the application.
for path in STRINGS_FILES:
    source = path.read_text(encoding="utf-8")
    if not re.search(r'<string\s+name="app_name"[^>]*>New World Craft</string>', source):
        raise SystemExit(f"Full NWC app label is not set in {path}.")
    if not re.search(r'<string\s+name="app_short_name"[^>]*>NWC</string>', source):
        raise SystemExit(f"Short NWC label is not set in {path}.")

old_terms = ("BOUNTY CLIENT", "BOUNTY LAUNCHER", "Bounty Launcher", "Bounty Client", "AmberLauncher", "BL-Client")
for path in JAVA.rglob("*.kt"):
    source = path.read_text(encoding="utf-8")
    for literal in re.findall(r'"(?:\\.|[^"\\])*"', source):
        for old in old_terms:
            if old in literal:
                raise SystemExit(f"Old visible brand {old!r} remains in {path.relative_to(ROOT)}: {literal[:160]}")

for old in ("AmberLauncher — Mod", "AmberLauncher — Modpack", "AmberLauncher — Resource Pack", "AmberLauncher — Shaderpack"):
    if old in manifest:
        raise SystemExit(f"Old Android component label remains in manifest: {old}")

print("New World Craft branding applied: full name 'New World Craft', short name 'NWC'.")
print("Launcher display name, app shortcuts and in-app visible brand strings verified.")
print("Android applicationId/internal package names preserved for update compatibility.")
print(f"Updated {len(set(changed_files))} source/resource files.")


# 7) Final Kotlin source repair after every legacy/theme migration and before Gradle.
# These fixes are deliberately applied at the end of the patch chain so later
# migrations cannot reintroduce the old malformed anchors.
PACKAGE_ROOT = JAVA / "com/israadev/nuxlauncher"

def kotlin_read(relative: str) -> str:
    path = PACKAGE_ROOT / relative
    if not path.is_file():
        raise SystemExit("Final NWC repair is missing Kotlin source: " + relative)
    return path.read_text(encoding="utf-8")


def kotlin_write(relative: str, source: str) -> None:
    path = PACKAGE_ROOT / relative
    path.write_text(source, encoding="utf-8")


def kotlin_add_import(source: str, package: str) -> str:
    line = "import " + package
    if line in source:
        return source
    package_match = re.search(r"(?m)^package [^\n]+\n", source)
    if package_match is None:
        raise SystemExit("Cannot add Kotlin import without package declaration: " + package)
    return source[:package_match.end()] + "\n" + line + source[package_match.end():]


def kotlin_matching(source: str, opening: int, left: str = "{", right: str = "}") -> int:
    if opening < 0 or opening >= len(source) or source[opening] != left:
        raise SystemExit("Invalid Kotlin delimiter start.")
    depth = 0
    state = "code"
    i = opening
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if state == "code":
            if source.startswith('"""', i):
                state = "raw"
                i += 2
            elif ch == '"':
                state = "string"
            elif ch == "'":
                state = "char"
            elif ch == "/" and nxt == "/":
                state = "line"
                i += 1
            elif ch == "/" and nxt == "*":
                state = "block"
                i += 1
            elif ch == left:
                depth += 1
            elif ch == right:
                depth -= 1
                if depth == 0:
                    return i
        elif state == "raw":
            if source.startswith('"""', i):
                state = "code"
                i += 2
        elif state == "string":
            if ch == "\\":
                i += 1
            elif ch == '"':
                state = "code"
        elif state == "char":
            if ch == "\\":
                i += 1
            elif ch == "'":
                state = "code"
        elif state == "line":
            if ch == "\n":
                state = "code"
        elif state == "block":
            if ch == "*" and nxt == "/":
                state = "code"
                i += 1
        i += 1
    raise SystemExit("Unclosed Kotlin delimiter in final repair.")


def normalize_literal_line_breaks(source: str) -> str:
    # A previous Python patch wrote the two characters backslash+n at the start
    # of Kotlin lines. Convert only those line-leading escapes, never string contents.
    source = re.sub(
        r"(?m)^([ \t]*)\\n([ \t]*)(?=\S)",
        lambda match: match.group(1) + "\n" + match.group(2),
        source
    )
    source = re.sub(r"(?m)^([ \t]*)\\n[ \t]*$", r"\1", source)
    return source


# 7a) Repair line-leading escaped newlines in generated shared UI files.
for relative in (
    "ui/screens/BLAccountDarkGlass.kt",
    "ui/screens/BLHomeScene.kt",
    "ui/dialogs/NuxKeyPickerDialog.kt",
    "GameActivity.kt",
):
    path = PACKAGE_ROOT / relative
    if path.is_file():
        before = path.read_text(encoding="utf-8")
        after = normalize_literal_line_breaks(before)
        if relative == "ui/screens/BLAccountDarkGlass.kt":
            # The legacy account generator may append literal escaped newline tokens.
            # Remove both one- and two-backslash variants before Kotlin compilation.
            after = after.replace("\\\\n", "\n").replace("\\n", "\n")
            if "\\n" in after or "\\\\n" in after:
                raise SystemExit("BLAccountDarkGlass still contains a literal newline escape.")
        if after != before:
            path.write_text(after, encoding="utf-8")

# Rebuild BLHomeScene from its checked-in template; all its compile-time imports
# must be physical import lines, not strings introduced by a previous code generator.
home_template_path = ROOT / "BL-CLIENT-ANDROID/BLHomeScene.kt"
if not home_template_path.is_file():
    raise SystemExit("Checked-in BLHomeScene source template is missing.")
home_scene = home_template_path.read_text(encoding="utf-8")
home_scene = home_scene.replace(
    "    BoxWithConstraints(modifier.fillMaxSize()) {",
    "    BoxWithConstraints(modifier.fillMaxSize()) {\n        val homeAvailableHeight = this.maxHeight",
    1
)
home_scene = home_scene.replace(
    "max = (maxHeight * 0.34f).coerceIn(110.dp, 174.dp)",
    "max = (homeAvailableHeight * 0.34f).coerceIn(110.dp, 174.dp)"
)
# Drop only the onboarding overlay callbacks; preserve normal Home layout events.
home_scene = home_scene.replace("    val guideController = LocalBLGuideController.current\n", "")
home_scene = re.sub(
    r'\.onGloballyPositioned \{ guideController\?\.capture\("[^"]+", it\.boundsInRoot\(\)\) \}',
    "",
    home_scene
)
home_scene = home_scene.replace("        guideController?.let { BLSpotlightGuideOverlay(it) }\n", "")
if "guideController" in home_scene or "LocalBLGuideController" in home_scene or "BLSpotlightGuideOverlay" in home_scene:
    raise SystemExit("A first-launch guide dependency remains in BLHomeScene.")
kotlin_write("ui/screens/BLHomeScene.kt", home_scene)

# 7b) Dashboard: keep one named argument per Home composable parameter.
dashboard_path = PACKAGE_ROOT / "ui/screens/DashboardScreen.kt"
dashboard = kotlin_read("ui/screens/DashboardScreen.kt")
home_call = dashboard.find("BLHomeScene(")
if home_call >= 0:
    open_args = dashboard.find("(", home_call)
    close_args = kotlin_matching(dashboard, open_args, "(", ")")
    raw_args = dashboard[open_args + 1:close_args]
    segments = []
    start = 0
    paren = brace = bracket = 0
    state = "code"
    i = 0
    while i < len(raw_args):
        ch = raw_args[i]
        nxt = raw_args[i + 1] if i + 1 < len(raw_args) else ""
        if state == "code":
            if raw_args.startswith('"""', i):
                state = "raw"
                i += 2
            elif ch == '"':
                state = "string"
            elif ch == "'":
                state = "char"
            elif ch == "/" and nxt == "/":
                state = "line"
                i += 1
            elif ch == "/" and nxt == "*":
                state = "block"
                i += 1
            elif ch == "(":
                paren += 1
            elif ch == ")":
                paren -= 1
            elif ch == "{":
                brace += 1
            elif ch == "}":
                brace -= 1
            elif ch == "[":
                bracket += 1
            elif ch == "]":
                bracket -= 1
            elif ch == "," and paren == 0 and brace == 0 and bracket == 0:
                segments.append(raw_args[start:i])
                start = i + 1
        elif state == "raw":
            if raw_args.startswith('"""', i):
                state = "code"
                i += 2
        elif state == "string":
            if ch == "\\":
                i += 1
            elif ch == '"':
                state = "code"
        elif state == "char":
            if ch == "\\":
                i += 1
            elif ch == "'":
                state = "code"
        elif state == "line":
            if ch == "\n":
                state = "code"
        elif state == "block":
            if ch == "*" and nxt == "/":
                state = "code"
                i += 1
        i += 1
    if raw_args[start:].strip():
        segments.append(raw_args[start:])
    last_index = {}
    for index, segment in enumerate(segments):
        match = re.match(r"(?s)^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=", segment)
        if match:
            last_index[match.group(1)] = index
    filtered = []
    for index, segment in enumerate(segments):
        match = re.match(r"(?s)^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=", segment)
        if match and last_index.get(match.group(1)) != index:
            continue
        value = segment.strip().rstrip(",").strip()
        if value:
            filtered.append(value)
    normalized_args = "\n" + ",\n".join("            " + item for item in filtered) + "\n        "
    if normalized_args.strip() != raw_args.strip():
        dashboard = dashboard[:open_args + 1] + normalized_args + dashboard[close_args:]
        dashboard_path.write_text(dashboard, encoding="utf-8")

# 7c) Restore the complete HomeBackground helper. The two user wallpapers are static
# assets in this build, so this helper no longer needs the abandoned video path.
dashboard = kotlin_read("ui/screens/DashboardScreen.kt")
home_start = dashboard.find("@Composable\nprivate fun HomeBackground(")
home_end = dashboard.find("/** Gambar bawaan", home_start)
if home_start >= 0 and home_end > home_start:
    home_helper = """@Composable
private fun HomeBackground(
    customFile: File?,
    version: Int,
    videoFile: File?,
    animate: Boolean,
    videoVolume: Float,
    ambient: AmbientState?,
    modifier: Modifier = Modifier
) {
    Image(
        painter = painterResource(id = R.drawable.bounty_background_primary),
        contentDescription = null,
        contentScale = ContentScale.Crop,
        modifier = modifier.fillMaxSize()
    )
}

"""
    dashboard = dashboard[:home_start] + home_helper + dashboard[home_end:]
    dashboard = kotlin_add_import(dashboard, "androidx.compose.foundation.Image")
    dashboard = kotlin_add_import(dashboard, "androidx.compose.ui.res.painterResource")
    dashboard = kotlin_add_import(dashboard, "androidx.compose.ui.layout.ContentScale")
    kotlin_write("ui/screens/DashboardScreen.kt", dashboard)
else:
    raise SystemExit("Cannot locate HomeBackground composable boundaries for final repair.")

# 7d) Keep the restored Home-screen recovery action in the final copied composable.
home_scene = kotlin_read("ui/screens/BLHomeScene.kt")
home_signature_start = home_scene.find("fun BLHomeScene(")
home_signature_end = home_scene.find(") {", home_signature_start)
if home_signature_start < 0 or home_signature_end < 0:
    raise SystemExit("Cannot locate BLHomeScene signature for the restore action.")
signature = home_scene[home_signature_start:home_signature_end]
if "onRestoreGame:" not in signature:
    play_param = "    onPlay: () -> Unit,"
    if play_param not in signature:
        raise SystemExit("Cannot insert restore callback beside the Home Play callback.")
    signature = signature.replace(play_param, play_param + "\n    onRestoreGame: () -> Unit,", 1)
    home_scene = home_scene[:home_signature_start] + signature + home_scene[home_signature_end:]

if "onClick = onRestoreGame" not in home_scene:
    play_label = home_scene.find('label = "Играть"')
    if play_label < 0:
        raise SystemExit("Cannot locate the Home Play button for the restore action.")
    row_start = home_scene.rfind("            Row(", 0, play_label)
    row_paren = home_scene.find("(", row_start)
    row_paren_end = kotlin_matching(home_scene, row_paren, "(", ")")
    # Row modifiers may contain onGloballyPositioned { ... } lambdas inside
    # their arguments. The Row content lambda is the final ") {" before Play.
    row_content_marker = home_scene.rfind(") {", row_paren, play_label)
    if row_paren_end < 0 or row_content_marker < row_paren_end:
        raise SystemExit("Cannot locate the Home Play Row content lambda.")
    row_brace = row_content_marker + 2
    row_brace_end = kotlin_matching(home_scene, row_brace)
    restore_button = """
            HomeGlassButton(
                label = "Восстановить игру",
                modifier = Modifier.fillMaxWidth(),
                compact = true,
                enabled = instance != null && !legacyBuild,
                onClick = onRestoreGame
            )
"""
    home_scene = home_scene[:row_brace_end + 1] + restore_button + home_scene[row_brace_end + 1:]
kotlin_write("ui/screens/BLHomeScene.kt", home_scene)

# 7d) Repair the Compose-only key picker source after normalizing line-leading escapes.
key_picker_path = PACKAGE_ROOT / "ui/dialogs/NuxKeyPickerDialog.kt"
if key_picker_path.is_file():
    key_picker = normalize_literal_line_breaks(key_picker_path.read_text(encoding="utf-8"))
    key_picker_path.write_text(key_picker, encoding="utf-8")

# 7e) Restore the checked-in launch-screen implementation and its real animation API.
launch_template_path = ROOT / "BL-CLIENT-ANDROID/BLLaunchExperience.kt"
if not launch_template_path.is_file():
    raise SystemExit("Checked-in BLLaunchExperience source template is missing.")
launch = launch_template_path.read_text(encoding="utf-8")
launch = launch.replace("Bounty Launcher", "New World Craft").replace("BOUNTY CLIENT", "New World Craft")
launch_function = launch.find("fun BLLaunchExperience(")
launch_annotation = launch.rfind("@Composable", 0, launch_function)
launch_open = launch.find("{", launch_function)
if launch_function < 0 or launch_annotation < 0 or launch_open < 0:
    raise SystemExit("Cannot locate the checked-in launch experience wrapper.")
launch_close = kotlin_matching(launch, launch_open)
launch_wrapper = """@Composable
fun BLLaunchExperience(content: @Composable () -> Unit) {
    var splashVisible by rememberSaveable { mutableStateOf(true) }

    LaunchedEffect(Unit) {
        BLSoundEffects.playStartup()
        delay(1500)
        splashVisible = false
    }

    Box(Modifier.fillMaxSize()) {
        content()
        AnimatedVisibility(
            visible = splashVisible,
            enter = fadeIn(tween(160)),
            exit = fadeOut(tween(280))
        ) {
            BLIntroSplash()
        }
    }
}"""
launch = launch[:launch_annotation] + launch_wrapper + launch[launch_close + 1:]
if "BLGuideController" in launch or "LocalBLGuideController" in launch:
    raise SystemExit("A first-launch guide dependency remains in BLLaunchExperience.")
kotlin_write("ui/screens/BLLaunchExperience.kt", launch)

# First-launch spotlight tutorials are intentionally removed in this version.
# The Home and app-entry screens must not depend on the deleted guide controller.

# Every screen imports blHomeGlass from ui.screens. Keep the compatibility
# extension next to blLiquidGlass so all legacy and new sections resolve one material.
design = kotlin_read("ui/screens/BLDesignSystem.kt")
if "fun Modifier.blHomeGlass(" not in design:
    # Keep this compatibility surface a regular Modifier extension. The upstream
    # design source can expose a composable glass helper, which cannot be invoked
    # from non-composable modifier adapters used by legacy sections.
    design += """

/** Shared Home Liquid Glass material used by account, settings and legacy components. */
fun Modifier.blHomeGlass(shape: Shape, selected: Boolean = false): Modifier {
    val top = if (selected) 0.19f else 0.12f
    val edge = if (selected) 0.48f else 0.34f
    return this
        .shadow(if (selected) 18.dp else 12.dp, shape, clip = false)
        .clip(shape)
        .background(
            Brush.verticalGradient(
                listOf(
                    Color.White.copy(alpha = if (selected) 0.23f else 0.16f),
                    Color.White.copy(alpha = 0.055f),
                    Color(0xFF536B86).copy(alpha = 0.19f)
                )
            ),
            shape
        )
        .background(
            Brush.linearGradient(
                colors = listOf(
                    Color.White.copy(alpha = 0.12f),
                    Color.Transparent,
                    Color.White.copy(alpha = 0.025f),
                    Color.Transparent
                )
            ),
            shape
        )
        .border(
            1.dp,
            Brush.linearGradient(
                listOf(
                    Color.White.copy(alpha = edge),
                    Color.White.copy(alpha = 0.10f),
                    Color.White.copy(alpha = 0.24f)
                )
            ),
            shape
        )
}
"""
kotlin_write("ui/screens/BLDesignSystem.kt", design)

# 7f) Ensure Minecraft network HUD telemetry is declared inside its owning object.
overlay = kotlin_read("ui/control/BLFeaturesOverlay.kt")
overlay = kotlin_add_import(overlay, "kotlinx.coroutines.flow.MutableStateFlow")
overlay = kotlin_add_import(overlay, "kotlinx.coroutines.flow.asStateFlow")
object_start = overlay.find("object BLFeaturesTelemetry")
if object_start < 0:
    raise SystemExit("BLFeaturesTelemetry object is missing from the game HUD source.")
object_open = overlay.find("{", object_start)
object_close = kotlin_matching(overlay, object_open)
telemetry_parts = []
if "data class ServerEndpoint(" not in overlay[object_open:object_close]:
    telemetry_parts.append("    data class ServerEndpoint(val host: String, val port: Int)")
if "private val mutableServer =" not in overlay[object_open:object_close]:
    telemetry_parts.append("    private val mutableServer = MutableStateFlow<ServerEndpoint?>(null)")
if re.search(r"(?m)^\s*val server\s*=", overlay[object_open:object_close]) is None:
    telemetry_parts.append("    val server = mutableServer.asStateFlow()")
if "private val mutablePing =" not in overlay[object_open:object_close]:
    telemetry_parts.append("    private val mutablePing = MutableStateFlow<Int?>(null)")
if re.search(r"(?m)^\s*val pingMs\s*=", overlay[object_open:object_close]) is None:
    telemetry_parts.append("    val pingMs = mutablePing.asStateFlow()")
if "private val connecting =" not in overlay[object_open:object_close]:
    telemetry_parts.append('    private val connecting = Regex("""(?i)Connecting to (?:server )?(\\[[^]]+\\]|[^,\\s]+)[,\\s]+(\\d{1,5})""")')
if "fun onLogLine(line: String)" not in overlay[object_open:object_close]:
    telemetry_parts.append("""    fun onLogLine(line: String) {
        val match = connecting.find(line)
        if (match != null) {
            val host = match.groupValues[1].trim().removePrefix("[").removeSuffix("]").substringAfterLast("/")
            val port = match.groupValues[2].toIntOrNull()?.takeIf { it in 1..65535 }
            if (!host.isNullOrBlank() && port != null) {
                mutableServer.value = ServerEndpoint(host, port)
                mutablePing.value = null
            }
        } else if (line.contains("Disconnected from server", true) ||
            line.contains("Stopping!", true) || line.contains("Connection closed", true)
        ) {
            mutableServer.value = null
            mutablePing.value = null
        }
    }""")
if "fun setPing(value: Int?)" not in overlay[object_open:object_close]:
    telemetry_parts.append("""    fun setPing(value: Int?) {
        mutablePing.value = value?.coerceIn(1, 60000)
    }""")
if telemetry_parts:
    overlay = overlay[:object_close] + "\n\n" + "\n\n".join(telemetry_parts) + "\n" + overlay[object_close:]
kotlin_write("ui/control/BLFeaturesOverlay.kt", overlay)

# 7g) The old in-game menu still reads the exact framebuffer dimensions. Persist them
# in BLStretchConfig as well as the newer Stretch screen so the legacy source compiles.
stretch_path = PACKAGE_ROOT / "core/settings/BLStretchPrefs.kt"
stretch = kotlin_read("core/settings/BLStretchPrefs.kt")
if "customWidthPx" not in stretch:
    stretch, count = re.subn(
        r'(?m)^(    val mode: String = "free")\n(\))',
        r'\1,\n    val customWidthPx: Int? = null,\n    val customHeightPx: Int? = null\n\2',
        stretch,
        count=1
    )
    if count != 1:
        raise SystemExit("Cannot add custom framebuffer dimensions to BLStretchConfig.")
if "custom_width_px" not in stretch:
    mode_marker = '        val mode = p.getString("mode", "free")'
    mode_at = stretch.find(mode_marker)
    if mode_at < 0:
        raise SystemExit("Cannot locate BLStretchPrefs.load() mode variable.")
    mode_fallback = stretch.find('?: "free"', mode_at)
    if mode_fallback < 0:
        raise SystemExit("Cannot locate BLStretchPrefs.load() mode fallback.")
    mode_end = stretch.find("\n", mode_fallback)
    if mode_end < 0:
        raise SystemExit("Cannot locate end of BLStretchPrefs.load() mode expression.")
    load_fields = (
        '\n        val customWidthPx = p.getInt("custom_width_px", -1).takeIf { it in 64..8192 }'
        '\n        val customHeightPx = p.getInt("custom_height_px", -1).takeIf { it in 64..8192 }'
    )
    stretch = stretch[:mode_end] + load_fields + stretch[mode_end:]
    model_anchor = "            mode = mode\n"
    if model_anchor not in stretch:
        model_anchor = "            mode = mode,\n"
    if model_anchor not in stretch:
        raise SystemExit("Cannot locate BLStretchConfig load constructor.")
    model_fields = (
        "            mode = mode,\n"
        "            customWidthPx = customWidthPx,\n"
        "            customHeightPx = customHeightPx\n"
    )
    stretch = stretch.replace(model_anchor, model_fields, 1)
if '.putInt("custom_width_px"' not in stretch:
    save_anchor = '.putString("mode", mode)'
    if save_anchor not in stretch:
        raise SystemExit("Cannot locate BLStretchPrefs.save() mode persistence.")
    stretch = stretch.replace(
        save_anchor,
        save_anchor + '\n'
        '            .putInt("custom_width_px", config.customWidthPx?.coerceIn(64, 8192) ?: -1)\n'
        '            .putInt("custom_height_px", config.customHeightPx?.coerceIn(64, 8192) ?: -1)',
        1
    )
kotlin_write("core/settings/BLStretchPrefs.kt", stretch)

# 7h) Repair GameActivity callback scopes. Activity-private auto-hide state must not
# be referenced from the separate Compose overlay callback; the Activity observer owns it.
game = kotlin_read("GameActivity.kt")
game = re.sub(
    r'(?m)^[ \t]*hideControlsFor\("mouse fisik \(lapisan sentuh\)"\)\s*\n',
    "",
    game
)
game_lines = game.splitlines()
for line_index, line in enumerate(game_lines):
    if "onToggleControls =" in line and "controlsHiddenByPhysical" in line:
        indent = line[:len(line) - len(line.lstrip())]
        game_lines[line_index] = indent + "onToggleControls = { isControlVisible = !isControlVisible },"
        break
game = "\n".join(game_lines) + "\n"
kotlin_write("GameActivity.kt", game)

# 7i) Keep the complete keyboard/mouse Settings page built by patch196 unchanged.

# 7j) Verify all corrected integration points are present before APK compilation.
final_checks = {
    "ui/screens/DashboardScreen.kt": (
        "private fun HomeBackground(",
        "R.drawable.bounty_background_primary",
        "onRestoreGame"
    ),
    "ui/screens/BLAccountDarkGlass.kt": (
        "fun Modifier.blAccountGlass(",
        "BLAccountColors"
    ),
    "ui/screens/BLDesignSystem.kt": (
        "fun Modifier.blLiquidGlass(",
        "fun Modifier.blHomeGlass(",
        ".shadow(if (selected) 18.dp else 12.dp, shape, clip = false)",
        "Brush.verticalGradient("
    ),
    "ui/screens/BLHomeScene.kt": (
        "fun BLHomeScene(",
        "onSelectInstance",
        "onRestoreGame:"
    ),
    "ui/dialogs/NuxKeyPickerDialog.kt": (
        "fun NuxKeyPickerDialog(",
        "NuxDialog("
    ),
    "ui/control/BLFeaturesOverlay.kt": (
        "fun onLogLine(line: String)",
        "data class ServerEndpoint(",
        "fun setPing(value: Int?)"
    ),
    "core/settings/BLStretchPrefs.kt": (
        "customWidthPx",
        "customHeightPx",
        "custom_width_px",
        "custom_height_px"
    ),
    "ui/screens/BLLaunchExperience.kt": (
        "import androidx.compose.animation.core.animateFloatAsState",
        "animateFloatAsState("
    ),
    "ui/screens/SettingsScreen.kt": (
        "Подключённые устройства",
        "onOpenGuiEditor"
    ),
}
for relative, tokens in final_checks.items():
    source = kotlin_read(relative)
    for token in tokens:
        if token not in source:
            raise SystemExit("Final Kotlin repair validation failed in " + relative + ": " + token)
for relative in ("ui/screens/BLHomeScene.kt", "ui/screens/BLAccountDarkGlass.kt"):
    source = kotlin_read(relative)
    if "\\n" in source or "\\\\n" in source:
        raise SystemExit("Literal escaped newline remains in generated Kotlin source: " + relative)
launch = kotlin_read("ui/screens/BLLaunchExperience.kt")
if "animateFloatAsState(" not in launch or "import androidx.compose.animation.core.animateFloatAsState" not in launch:
    raise SystemExit("BLLaunchExperience animation API is incomplete.")
settings = kotlin_read("ui/screens/SettingsScreen.kt")
# Final guard for a legacy orphan token that used to survive just before the
# inserted physical-device controls, producing "Unresolved reference BL".
settings, orphan_bl_count = re.subn(
    r'(?m)^([ \t]*)BL[ \t]+(?=SettingsGroup\("Подключённые устройства"\))',
    r'\1',
    settings,
    count=1,
)
if re.search(r'(?m)^[ \t]*BL[ \t]+SettingsGroup\("Подключённые устройства"\)', settings):
    raise SystemExit("Orphaned BL token remains before the connected-device SettingsGroup.")
if orphan_bl_count:
    kotlin_write("ui/screens/SettingsScreen.kt", settings)
    print("Removed one orphaned BL token before the connected-device SettingsGroup.")
for token in (
    'SettingsGroup("Подключённые устройства")',
    "onOpenGuiEditor",
    "hideTouchControlsOnPhysicalKeyboard",
    "hideTouchControlsOnPhysicalMouse",
    "SettingSwitchRow("
):
    if token not in settings:
        raise SystemExit("Full keyboard/mouse Settings page was lost: " + token)

if "LocalBLGuideController" in kotlin_read("ui/screens/BLHomeScene.kt"):
    raise SystemExit("Home still depends on removed first-launch onboarding.")
if "BLGuideController" in kotlin_read("ui/screens/BLLaunchExperience.kt"):
    raise SystemExit("Launch screen still depends on removed first-launch onboarding.")

# Do not leave escaped-newline tokens at the start of generated Kotlin lines.
for relative in (
    "ui/screens/BLAccountDarkGlass.kt",
    "ui/screens/BLHomeScene.kt",
    "ui/dialogs/NuxKeyPickerDialog.kt",
    "GameActivity.kt",
):
    source = kotlin_read(relative)
    if re.search(r"(?m)^[ \t]*\\n", source):
        raise SystemExit("A literal backslash-n remains at the start of Kotlin source: " + relative)

# Print the exact generated Kotlin neighborhoods that previously reached
# Gradle with syntax/type errors. This makes source-level failures diagnosable
# before the packaging stage and guards the final edits below.
account_debug = kotlin_read("ui/screens/BLAccountDarkGlass.kt").splitlines()
print("=== NWC PRE-GRADLE CHECK: BLAccountDarkGlass.kt lines 80-110 ===")
for line_number in range(80, min(110, len(account_debug)) + 1):
    if line_number <= len(account_debug):
        print(f"{line_number}: {account_debug[line_number - 1]}")
settings_debug = kotlin_read("ui/screens/SettingsScreen.kt").splitlines()
settings_group_line = next(
    (i for i, line in enumerate(settings_debug) if 'SettingsGroup("Подключённые устройства")' in line),
    None
)
if settings_group_line is not None:
    print("=== NWC PRE-GRADLE CHECK: SettingsScreen.kt around connected-device group ===")
    for index in range(max(0, settings_group_line - 6), min(len(settings_debug), settings_group_line + 9)):
        print(f"{index + 1}: {settings_debug[index]}")
design_debug = kotlin_read("ui/screens/BLDesignSystem.kt").splitlines()
design_alias_line = next(
    (i for i, line in enumerate(design_debug) if "fun Modifier.blHomeGlass(" in line),
    None
)
if design_alias_line is not None:
    print("=== NWC PRE-GRADLE CHECK: BLDesignSystem.kt shared Home glass helper ===")
    for index in range(max(0, design_alias_line - 2), min(len(design_debug), design_alias_line + 35)):
        print(f"{index + 1}: {design_debug[index]}")

print("NWC 1.2.02 final Kotlin repair passed: Home arguments/background, account glass, input dialog, launch animation, telemetry, Stretch dimensions, device settings and Activity callback scopes.")

