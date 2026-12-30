#!/usr/bin/env python3
"""BL-Client 1.0.51 stable: navigation, button palette, download ETA, Minecraft ping and full HUD editor."""
from pathlib import Path
import os
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"

if os.environ.get("GITHUB_REF_NAME", "") != "bounty-client-release":
    raise SystemExit("Refusing to apply BOUNTY CLIENT 1.0.51 outside the stable release branch.")

version_file = ROOT / "BL_CLIENT_VERSION"
if version_file.read_text(encoding="utf-8").strip() != "1.0.50":
    raise SystemExit("Expected BL_CLIENT_VERSION 1.0.50 before patch 1.0.51.")

def read(rel: str) -> str:
    path = JAVA / rel
    if not path.is_file():
        raise SystemExit("Required Android source missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, data: str) -> None:
    path = JAVA / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding="utf-8")

def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(label + ": expected exactly one anchor, found " + str(count))
    return source.replace(old, new, 1)

def add_import(source: str, name: str) -> str:
    line = "import " + name
    if line in source:
        return source
    first = source.find("\n")
    if first < 0:
        raise SystemExit("Missing Kotlin package declaration while adding " + line)
    return source[:first + 1] + "\n" + line + "\n" + source[first + 1:]

# 1) Increment the production BL-Client package without changing its signing identity.
gradle_path = APP / "build.gradle.kts"
gradle = gradle_path.read_text(encoding="utf-8")
gradle, count = re.subn(r"(?m)^(\s*versionCode\s*=\s*)1000050\s*$", r"\g<1>1000051", gradle)
if count == 0 and "versionCode = 1000051" not in gradle:
    raise SystemExit("Could not bump stable versionCode 1000050 -> 1000051.")
gradle = gradle.replace('?: "1.0.50"', '?: "1.0.51"')
if '?: "1.0.51"' not in gradle:
    raise SystemExit("Could not set stable versionName to 1.0.51.")
if 'applicationId = "com.bountygaming.blclient"' not in gradle or 'applicationId = "com.bountygaming.blclient.test"' in gradle:
    raise SystemExit("Stable BL-Client package ID changed unexpectedly.")
gradle_path.write_text(gradle, encoding="utf-8")
strings_path = APP / "src/main/res/values/strings.xml"
strings = strings_path.read_text(encoding="utf-8")
if '<string name="app_name">BL-Client</string>' not in strings:
    raise SystemExit("Stable app label must remain BL-Client.")
version_file.write_text("1.0.51\n", encoding="utf-8")

# 2) There must be one hamburger only: on the Home screen. Remove every inner-screen call
# and persist the result (the old 1.0.50 patch forgot this final write).
def matching_call_paren(source: str, opening: int) -> int:
    depth, state, i = 0, "code", opening
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if state == "code":
            if ch == '"': state = "string"
            elif ch == "'": state = "char"
            elif ch == "/" and nxt == "/": state = "line"; i += 1
            elif ch == "/" and nxt == "*": state = "block"; i += 1
            elif ch == "(": depth += 1
            elif ch == ")":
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
    raise SystemExit("Could not match BLNavigationMenu call parentheses.")

dashboard = read("ui/screens/DashboardScreen.kt")
removed = 0
while "BLNavigationMenu(" in dashboard:
    call = dashboard.find("BLNavigationMenu(")
    close = matching_call_paren(dashboard, dashboard.find("(", call))
    line_start = dashboard.rfind("\n", 0, call) + 1
    line_end = dashboard.find("\n", close + 1)
    if line_end < 0: line_end = len(dashboard)
    if dashboard[line_start:call].strip() == "" and dashboard[close + 1:line_end].strip() == "":
        dashboard = dashboard[:line_start] + dashboard[line_end + (1 if line_end < len(dashboard) else 0):]
    else:
        dashboard = dashboard[:call] + dashboard[close + 1:]
    removed += 1
write("ui/screens/DashboardScreen.kt", dashboard)
home = read("ui/screens/BLHomeScene.kt")
if "BLNavigationMenu(" in dashboard or home.count("BLNavigationMenu(") != 1:
    raise SystemExit("Expected zero inner-screen menus and exactly one Home hamburger.")
if "Alignment.TopStart" not in home:
    responsive_home_has_account = (
        ".verticalScroll(homeScrollState)" in home
        and "BLNavigationMenu(" in home
        and 'onNavigate("accounts")' in home
        and 'capture("profile"' in home
    )
    if not responsive_home_has_account:
        raise SystemExit("Account shortcut is missing from the responsive Home navigation.")
print("Navigation: removed " + str(removed) + " inner-screen hamburger call(s); one Home menu remains.")

# 3) Prevent Android 13+ themed monochrome icons from replacing the supplied red artwork.
icon_path = APP / "src/main/res/mipmap-anydpi-v26/bl_client_launcher_icon.xml"
icon_xml = icon_path.read_text(encoding="utf-8")
icon_xml = re.sub(r"\s*<monochrome\b[^>]*/>", "", icon_xml)
if "<monochrome" in icon_xml or "@drawable/bounty_client_app_icon_foreground" not in icon_xml:
    raise SystemExit("Red adaptive-icon foreground validation failed.")
icon_path.write_text(icon_xml, encoding="utf-8")
manifest = (APP / "src/main/AndroidManifest.xml").read_text(encoding="utf-8")
if manifest.count('@mipmap/bl_client_launcher_icon') < 6:
    raise SystemExit("Main app, round icon and import aliases must all use the red icon.")
if re.search(r'android:(?:icon|roundIcon)="@mipmap/(?:ic_launcher|ic_launcher_round)"', manifest):
    raise SystemExit("A legacy launcher icon reference remains.")

# 4) Normalize high-luminance NuxButton fills, including legacy callers passing the white accent.
components = read("ui/components/NuxComponents.kt")
components = once(
    components,
    "    val filled = backgroundColor.alpha >= 0.9f && backgroundColor.luminance() > 0.45f\n",
    """    val resolvedBackground = if (backgroundColor.alpha >= 0.90f && backgroundColor.luminance() >= 0.72f) {
        Color(0xFF353D47)
    } else backgroundColor
    val normalizedBrightFill = resolvedBackground != backgroundColor
    val filled = resolvedBackground.alpha >= 0.9f && resolvedBackground.luminance() > 0.45f
""",
    "darken bright NuxButton fills"
)
components = once(
    components,
    "        filled && (contentColor == Color.Unspecified || contentColor.luminance() > 0.6f) -> NuxColors.Ink\n",
    "        normalizedBrightFill -> Color.White\n        filled && (contentColor == Color.Unspecified || contentColor.luminance() > 0.6f) -> NuxColors.Ink\n",
    "white text on normalized dark NuxButton"
)
components = once(
    components,
    "        !filled && backgroundColor.alpha < 0.5f && contentColor != Color.Unspecified &&\n",
    "        !filled && resolvedBackground.alpha < 0.5f && contentColor != Color.Unspecified &&\n",
    "NuxButton contrast uses resolved background"
)
# The branded source has several NuxButton implementation branches. Normalize the
# Actual branded button implementation has multiple explicit bright-fill branches.
if "fun NuxButton(" not in components:
    raise SystemExit("NuxButton function is missing.")
components, direct_account_fill = re.subn(
    r"\.background\(BLAccountColors\.Button\s*,\s*shape\)",
    ".background(Color(0xFF353D47), shape)",
    components
)
components, white_modifier_fill = re.subn(
    r"Modifier\.background\(Color\.White\s*,\s*shape\)",
    "Modifier.background(Color(0xFF353D47), shape)",
    components
)
components, white_chain_fill = re.subn(
    r"\.background\(Color\.White\s*,\s*shape\)",
    ".background(Color(0xFF353D47), shape)",
    components
)
components, legacy_background_fill = re.subn(
    r"\.background\(if\s*\(enabled\)\s*backgroundColor\s+else\s*NuxColors\.SurfaceWhite\s*,\s*shape\)",
    ".background(if (enabled) resolvedBackground else NuxColors.SurfaceWhite, shape)",
    components,
    count=1
)
if not (direct_account_fill + white_modifier_fill + white_chain_fill + legacy_background_fill):
    raise SystemExit("No active bright NuxButton fill expression was found.")
write("ui/components/NuxComponents.kt", components)

# Preserve the redesigned BOUNTY Liquid Glass button; legacy darkening rules must not replace it.
if (
    "private fun HomeGlassButton(" in home
    and ".blLiquidGlass(shape, selected = primary)" in home
    and ".scale(buttonScale)" in home
):
    if "color = Color.Transparent" not in home or "color = Color.White.copy(alpha = if (enabled) 1f else 0.55f)" not in home:
        raise SystemExit("Redesigned BOUNTY HomeGlassButton lost its transparent surface or readable label.")
    print("Preserved the responsive BOUNTY Liquid Glass HomeGlassButton and press animation.")
elif "private fun HomeGlassButton(" in home and "Color(0x885B7897)" in home and ".hoverable(interaction)" in home:
    if "color = Color.White.copy(alpha = if (enabled) 1f else 0.55f)" not in home:
        raise SystemExit("BOUNTY HomeGlassButton lost its readable white label.")
    print("Preserved the BOUNTY 1.1.0 translucent animated HomeGlassButton palette.")
else:
    home = once(
        home,
        "color = if (primary) Color.White else Color.Black.copy(alpha = if (enabled) 0.31f else 0.18f),",
        "color = if (primary) Color(0xFF353D47) else Color.Black.copy(alpha = if (enabled) 0.31f else 0.18f),",
        "dark Home action surface"
    )
    home_button_start = home.find("private fun HomeGlassButton(")
    if home_button_start < 0:
        raise SystemExit("HomeGlassButton function is missing.")
    home_button_end = home.find("\\n@Composable", home_button_start + 1)
    if home_button_end < 0:
        home_button_end = len(home)
    home_button = home[home_button_start:home_button_end]
    home_button, home_fill_count = re.subn(
        r"if\\s*\\(primary\\)\\s*Color\\.White",
        "if (primary) Color(0xFF353D47)",
        home_button
    )
    if home_fill_count == 0 and "if (primary) Color(0xFF353D47)" not in home_button:
        raise SystemExit("HomeGlassButton primary fill is not recognized.")
    home = home[:home_button_start] + home_button + home[home_button_end:]
    home = once(
        home,
        "                color = if (primary) Color(0xFF101114) else Color.White.copy(alpha = if (enabled) 1f else 0.55f),",
        "                color = Color.White.copy(alpha = if (enabled) 1f else 0.55f),",
        "white text on dark Home button"
    )
    write("ui/screens/BLHomeScene.kt", home)

features = read("ui/screens/BLFeaturesScreen.kt")
old_button_palette = (
    "    val Button = Color(0xFFFFFFFF)\n    val ButtonText = Color(0xFF050505)"
)
legacy_blue_palette = (
    "    val Button = Color(0xB879B5D6)\n    val ButtonText = Color(0xFF10202D)"
)
dark_button_palette = (
    "    val Button = Color(0xFF353D47)\n    val ButtonText = Color(0xFFFFFFFF)"
)
neutral_glass_palette = (
    "    val Button = Color.White.copy(alpha = 0.17f)\n    val ButtonText = Color.White"
)
if old_button_palette in features:
    features = features.replace(old_button_palette, dark_button_palette, 1)
elif legacy_blue_palette in features:
    features = features.replace(legacy_blue_palette, dark_button_palette, 1)
elif dark_button_palette in features or neutral_glass_palette in features:
    # Preserve the already-correct current neutral white Liquid Glass button palette.
    pass
else:
    raise SystemExit("BL-Features save button palette is unknown; refusing to alter its action.")
features = features.replace(
    "Сетевой индикатор и телеметрия соединения. Ping появится при подключении игрового источника данных.",
    "Показывает задержку до Minecraft-сервера в миллисекундах (ms), а не в секундах."
)
features = features.replace(
    "Оценка TCP-задержки до сервера после подключения. Это сетевой RTT, а не внутриигровой KeepAlive ping.",
    "Показывает задержку до Minecraft-сервера в миллисекундах (ms), а не в секундах."
)
features = features.replace(
    "Показывает измеренную сетевую задержку до игрового сервера после подключения.",
    "Показывает измеренную задержку до Minecraft-сервера в миллисекундах (ms)."
)
write("ui/screens/BLFeaturesScreen.kt", features)

# The 1.0.50 branding sweep intentionally skipped NuxDownloadProgressDialog.kt.
white_button_replacements = 0
for kotlin_file in JAVA.rglob("*.kt"):
    source = kotlin_file.read_text(encoding="utf-8")
    updated, count = re.subn(
        r"containerColor\s*=\s*Color\.White\s*,\s*contentColor\s*=\s*Color\.Black",
        "containerColor = Color(0xFF353D47), contentColor = Color.White",
        source
    )
    if count:
        kotlin_file.write_text(updated, encoding="utf-8")
        white_button_replacements += count
print("Normalized explicit white Material button fills: " + str(white_button_replacements))

# 5) Use a continuous, smoothed byte-rate sample; the previous effect restarted on every byte tick.
dialog = read("ui/dialogs/NuxDownloadProgressDialog.kt")
dialog = add_import(dialog, "androidx.compose.runtime.rememberUpdatedState")
dialog = add_import(dialog, "kotlinx.coroutines.delay")
dialog = add_import(dialog, "kotlinx.coroutines.isActive")
sampler = re.compile(
    r"    var sampleBaseBytes by remember\(bytesTotal\).*?    val effectiveSpeed = if \(bytesPerSecond > 0L\) bytesPerSecond else sampledSpeed\n",
    re.S
)
sampler_code = r'''    val latestBytesRead = rememberUpdatedState(bytesRead)
    val latestPaused = rememberUpdatedState(isPaused)
    var sampledSpeed by remember { mutableLongStateOf(0L) }
    LaunchedEffect(Unit) {
        var baselineBytes = latestBytesRead.value.coerceAtLeast(0L)
        var baselineAt = SystemClock.elapsedRealtime()
        var lastProgressAt = baselineAt
        var filteredRate = 0L
        while (isActive) {
            delay(750L)
            val now = SystemClock.elapsedRealtime()
            val currentBytes = latestBytesRead.value.coerceAtLeast(0L)
            if (latestPaused.value || currentBytes < baselineBytes) {
                baselineBytes = currentBytes
                baselineAt = now
                lastProgressAt = now
                filteredRate = 0L
                sampledSpeed = 0L
            } else {
                val elapsed = now - baselineAt
                val delta = currentBytes - baselineBytes
                if (delta > 0L && elapsed >= 700L) {
                    val instantRate = delta * 1000L / elapsed
                    filteredRate = if (filteredRate == 0L) instantRate else (filteredRate * 2L + instantRate) / 3L
                    sampledSpeed = filteredRate.coerceAtLeast(0L)
                    baselineBytes = currentBytes
                    baselineAt = now
                    lastProgressAt = now
                } else if (now - lastProgressAt >= 2500L) {
                    filteredRate = 0L
                    sampledSpeed = 0L
                    baselineBytes = currentBytes
                    baselineAt = now
                    lastProgressAt = now
                }
            }
        }
    }
    val effectiveSpeed = sampledSpeed
'''
dialog, count = sampler.subn(sampler_code, dialog, count=1)
if count != 1:
    raise SystemExit("Could not replace the unstable download-speed sampler.")
eta_old = '''    val etaText = if (hasByteTotal && effectiveSpeed > 0L && bytesTotal > bytesRead) {
        val seconds = ceil((bytesTotal - bytesRead).toDouble() / effectiveSpeed.toDouble()).toLong()
        "Осталось: ~" + if (seconds >= 60) (seconds / 60).toString() + " мин" else seconds.toString() + " сек"
    } else if (isPaused) "Загрузка на паузе" else "Осталось: рассчитываем..."
'''
eta_new = '''    val etaText = when {
        isPaused -> "Загрузка на паузе"
        !hasByteTotal -> "Осталось: ожидаем размер файлов"
        bytesRead >= bytesTotal -> "Завершение текущего этапа..."
        effectiveSpeed <= 0L -> "Осталось: рассчитываем..."
        else -> {
            val seconds = ceil((bytesTotal - bytesRead).toDouble() / effectiveSpeed.toDouble()).toLong().coerceAtLeast(1L)
            val hours = seconds / 3600L
            val minutes = (seconds % 3600L) / 60L
            val remainder = seconds % 60L
            when {
                hours > 0L -> "Осталось: ~" + hours + " ч " + minutes + " мин"
                minutes > 0L -> "Осталось: ~" + minutes + " мин " + remainder + " сек"
                else -> "Осталось: ~" + remainder + " сек"
            }
        }
    }
'''
dialog = once(dialog, eta_old, eta_new, "remaining-time formatting")
dialog = dialog.replace('DownloadMetric("ВРЕМЯ", etaText)', 'DownloadMetric("ОСТАЛОСЬ", etaText)')
write("ui/dialogs/NuxDownloadProgressDialog.kt", dialog)

# 6) Measure Minecraft Java status ping using the real Status Request + Ping/Pong packets.
network = read("ui/control/BLFeaturesOverlay.kt")
for imp in (
    "android.os.SystemClock",
    "java.io.BufferedInputStream",
    "java.io.BufferedOutputStream",
    "java.io.ByteArrayOutputStream",
    "java.io.DataInputStream",
    "java.io.DataOutputStream"
):
    network = add_import(network, imp)

tcp_probe = '''            val measured = withContext(Dispatchers.IO) {
                runCatching {
                    val start = SystemClock.elapsedRealtime()
                    Socket().use { socket ->
                        socket.connect(InetSocketAddress(endpoint.host, endpoint.port), 1400)
                    }
                    (SystemClock.elapsedRealtime() - start).toInt().coerceAtLeast(1)
                }.getOrNull()
            }
'''
status_probe = '''            val measured = withContext(Dispatchers.IO) {
                minecraftServerStatusPing(endpoint)
            }
'''
network = once(network, tcp_probe, status_probe, "replace TCP connect timing with Minecraft status ping")
network = once(network, "            delay(8_000L)\n", "            delay(10_000L)\n", "set server-ping refresh interval")
network = once(
    network,
    '                        Text(pingMs?.let { "PING  " + it + " ms" } ?: if (server != null) "PING  ..." else "PING  —", color = Color.White, fontSize = 11.sp)\n                        Text("TCP RTT", color = Color(0xFFBDBDBD), fontSize = 7.sp)',
    '                        Text(pingMs?.let { "PING  " + it + " ms" } ?: "PING  —", color = Color.White, fontSize = 11.sp)\n                        Text("MINECRAFT STATUS RTT", color = Color(0xFFBDBDBD), fontSize = 7.sp)',
    "display Minecraft status latency in milliseconds"
)
status_helpers = r'''

private fun statusWriteVarInt(output: ByteArrayOutputStream, inputValue: Int) {
    var value = inputValue
    while (true) {
        if ((value and -128) == 0) {
            output.write(value)
            return
        }
        output.write((value and 127) or 128)
        value = value ushr 7
    }
}

private fun statusReadVarInt(input: DataInputStream): Int {
    var result = 0
    var shift = 0
    while (shift < 35) {
        val current = input.readUnsignedByte()
        result = result or ((current and 127) shl shift)
        if ((current and 128) == 0) return result
        shift += 7
    }
    throw java.io.IOException("Minecraft VarInt is too large.")
}

private fun statusWriteString(output: ByteArrayOutputStream, value: String) {
    val bytes = value.toByteArray(Charsets.UTF_8)
    statusWriteVarInt(output, bytes.size)
    output.write(bytes)
}

private fun statusSendPacket(output: DataOutputStream, payload: ByteArray) {
    val frameLength = ByteArrayOutputStream()
    statusWriteVarInt(frameLength, payload.size)
    output.write(frameLength.toByteArray())
    output.write(payload)
    output.flush()
}

private fun minecraftServerStatusPing(endpoint: BLFeaturesTelemetry.ServerEndpoint): Int? {
    return runCatching {
        Socket().use { socket ->
            socket.tcpNoDelay = true
            socket.connect(InetSocketAddress(endpoint.host, endpoint.port), 2500)
            socket.soTimeout = 2500
            val input = DataInputStream(BufferedInputStream(socket.getInputStream()))
            val output = DataOutputStream(BufferedOutputStream(socket.getOutputStream()))
            val host = endpoint.host.removePrefix("[").removeSuffix("]")
            if (host.isBlank() || host.toByteArray(Charsets.UTF_8).size > 255) return@use null

            val handshake = ByteArrayOutputStream()
            statusWriteVarInt(handshake, 0)
            statusWriteVarInt(handshake, -1)
            statusWriteString(handshake, host)
            handshake.write((endpoint.port ushr 8) and 255)
            handshake.write(endpoint.port and 255)
            statusWriteVarInt(handshake, 1)
            statusSendPacket(output, handshake.toByteArray())

            val statusRequest = ByteArrayOutputStream()
            statusWriteVarInt(statusRequest, 0)
            statusSendPacket(output, statusRequest.toByteArray())

            val statusLength = statusReadVarInt(input)
            if (statusLength !in 1..1_048_576) return@use null
            if (statusReadVarInt(input) != 0) return@use null
            val jsonLength = statusReadVarInt(input)
            if (jsonLength !in 0..statusLength) return@use null
            if (jsonLength > 0) input.readFully(ByteArray(jsonLength))

            val pingToken = System.nanoTime()
            val pingPacket = ByteArrayOutputStream()
            statusWriteVarInt(pingPacket, 1)
            DataOutputStream(pingPacket).writeLong(pingToken)
            val startedAt = SystemClock.elapsedRealtime()
            statusSendPacket(output, pingPacket.toByteArray())

            val pongLength = statusReadVarInt(input)
            if (pongLength !in 9..64) return@use null
            if (statusReadVarInt(input) != 1) return@use null
            if (input.readLong() != pingToken) return@use null
            (SystemClock.elapsedRealtime() - startedAt).toInt().coerceIn(1, 60000)
        }
    }.getOrNull()
}
'''
if "private fun minecraftServerStatusPing(" in network:
    raise SystemExit("Minecraft status-ping helper already exists before patch 1.0.51.")
network = network.rstrip() + "\n" + status_helpers
write("ui/control/BLFeaturesOverlay.kt", network)

# 7) A real, draggable editor for all four active HUD widgets inside BL-Features.
features = read("ui/screens/BLFeaturesScreen.kt")
for imp in (
    "com.israadev.nuxlauncher.core.controls.ControlLayoutManager",
    "androidx.compose.foundation.gestures.detectDragGestures",
    "androidx.compose.ui.input.pointer.pointerInput",
    "androidx.compose.ui.platform.LocalDensity",
    "androidx.compose.runtime.rememberUpdatedState",
    "kotlin.math.roundToInt"
):
    features = add_import(features, imp)

features = once(
    features,
    "    LaunchedEffect(context) { BLFeaturePrefs.load(context) }\n",
    "    LaunchedEffect(context) { BLFeaturePrefs.load(context); ControlLayoutManager.init(context) }\n",
    "load the actual in-game layout for CPU HUD editing"
)

start = features.find("@Composable\nprivate fun HudEditorCard")
end = features.find("\n@Composable\nprivate fun HudSlider", start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate the BL-Features HUD editor block.")
hud_editor = r'''@Composable
private fun HudEditorCard(config: BLFeatureSettings, context: Context) {
    val layoutButtons by ControlLayoutManager.buttons.collectAsState()
    val cpuButton = layoutButtons.firstOrNull { it.isSystem && it.systemAction == "FPS" }
        ?: ControlLayoutManager.getDefaultButtons().firstOrNull { it.isSystem && it.systemAction == "FPS" }

    var cpsX by remember(config.cpsXPercent) { mutableIntStateOf(config.cpsXPercent) }
    var cpsY by remember(config.cpsYPercent) { mutableIntStateOf(config.cpsYPercent) }
    var keysX by remember(config.keysXPercent) { mutableIntStateOf(config.keysXPercent) }
    var keysY by remember(config.keysYPercent) { mutableIntStateOf(config.keysYPercent) }
    var networkX by remember(config.networkXPercent) { mutableIntStateOf(config.networkXPercent) }
    var networkY by remember(config.networkYPercent) { mutableIntStateOf(config.networkYPercent) }
    var cpsScale by remember(config.cpsScalePercent) { mutableIntStateOf(config.cpsScalePercent) }
    var keysScale by remember(config.keysScalePercent) { mutableIntStateOf(config.keysScalePercent) }
    var networkScale by remember(config.networkScalePercent) { mutableIntStateOf(config.networkScalePercent) }
    var opacity by remember(config.hudOpacityPercent) { mutableIntStateOf(config.hudOpacityPercent) }
    var cpuX by remember(cpuButton?.xPercent) { mutableIntStateOf(cpuButton?.xPercent?.toInt() ?: 11) }
    var cpuY by remember(cpuButton?.yPercent) { mutableIntStateOf(cpuButton?.yPercent?.toInt() ?: 9) }
    var cpuWidth by remember(cpuButton?.widthDp) { mutableIntStateOf(cpuButton?.widthDp?.coerceIn(180, 360) ?: 226) }
    var cpuHeight by remember(cpuButton?.heightDp) { mutableIntStateOf(cpuButton?.heightDp?.coerceIn(58, 180) ?: 58) }

    val latestCpsPosition = rememberUpdatedState(cpsX to cpsY)
    val latestKeysPosition = rememberUpdatedState(keysX to keysY)
    val latestNetworkPosition = rememberUpdatedState(networkX to networkY)
    val latestCpuPosition = rememberUpdatedState(cpuX to cpuY)

    GlassCard {
        Text("Предпросмотр", color = BLFeatureColors.Primary, fontSize = 12.sp, fontWeight = FontWeight.Bold)
        Text(
            "Перетаскивай каждый блок прямо здесь. Для точной настройки используй ползунки ниже.",
            color = BLFeatureColors.Secondary, fontSize = 9.sp, lineHeight = 12.sp
        )
        BoxWithConstraints(
            Modifier.fillMaxWidth().height(174.dp).clip(RoundedCornerShape(12.dp))
                .background(Color(0xFF080808))
                .border(1.dp, BLFeatureColors.Border.copy(alpha = 0.18f), RoundedCornerShape(12.dp))
        ) {
            val previewWidthPx = with(LocalDensity.current) { maxWidth.toPx() }.coerceAtLeast(1f)
            val previewHeightPx = with(LocalDensity.current) { maxHeight.toPx() }.coerceAtLeast(1f)
            val previewAlpha = opacity / 100f
            val cpsPreviewScale = cpsScale / 100f
            val keysPreviewScale = keysScale / 100f
            val networkPreviewScale = networkScale / 100f
            val cpuWidthDp = cpuWidth.dp.coerceAtMost(maxWidth)
            val cpuHeightDp = cpuHeight.dp.coerceAtMost(maxHeight)
            val cpuLeft = (maxWidth * (cpuX / 100f) - cpuWidthDp / 2f)
                .coerceIn(0.dp, (maxWidth - cpuWidthDp).coerceAtLeast(0.dp))
            val cpuTop = (maxHeight * (cpuY / 100f) - cpuHeightDp / 2f)
                .coerceIn(0.dp, (maxHeight - cpuHeightDp).coerceAtLeast(0.dp))

            Box(
                Modifier.offset(
                    x = (maxWidth * (cpsX / 100f)).coerceAtMost((maxWidth - 80.dp).coerceAtLeast(0.dp)),
                    y = (maxHeight * (cpsY / 100f)).coerceAtMost((maxHeight - 22.dp).coerceAtLeast(0.dp))
                )
                    .pointerInput(previewWidthPx, previewHeightPx) {
                        var carryX = 0f
                        var carryY = 0f
                        detectDragGestures { change, amount ->
                            change.consume()
                            carryX += amount.x / previewWidthPx * 100f
                            carryY += amount.y / previewHeightPx * 100f
                            val deltaX = carryX.toInt()
                            val deltaY = carryY.toInt()
                            carryX -= deltaX
                            carryY -= deltaY
                            if (deltaX != 0 || deltaY != 0) {
                                val position = latestCpsPosition.value
                                cpsX = (position.first + deltaX).coerceIn(0, 90)
                                cpsY = (position.second + deltaY).coerceIn(0, 90)
                            }
                        }
                    }
                    .graphicsLayer { scaleX = cpsPreviewScale; scaleY = cpsPreviewScale; alpha = previewAlpha }
                    .background(BLFeatureColors.Nested, RoundedCornerShape(7.dp)).padding(6.dp)
            ) {
                Text("CPS  8 | 6", color = Color.White, fontSize = 9.sp)
            }
            Box(
                Modifier.offset(
                    x = (maxWidth * (keysX / 100f)).coerceAtMost((maxWidth - 128.dp).coerceAtLeast(0.dp)),
                    y = (maxHeight * (keysY / 100f)).coerceAtMost((maxHeight - 35.dp).coerceAtLeast(0.dp))
                )
                    .pointerInput(previewWidthPx, previewHeightPx) {
                        var carryX = 0f
                        var carryY = 0f
                        detectDragGestures { change, amount ->
                            change.consume()
                            carryX += amount.x / previewWidthPx * 100f
                            carryY += amount.y / previewHeightPx * 100f
                            val deltaX = carryX.toInt()
                            val deltaY = carryY.toInt()
                            carryX -= deltaX
                            carryY -= deltaY
                            if (deltaX != 0 || deltaY != 0) {
                                val position = latestKeysPosition.value
                                keysX = (position.first + deltaX).coerceIn(0, 90)
                                keysY = (position.second + deltaY).coerceIn(0, 90)
                            }
                        }
                    }
                    .graphicsLayer { scaleX = keysPreviewScale; scaleY = keysPreviewScale; alpha = previewAlpha }
                    .background(BLFeatureColors.Nested, RoundedCornerShape(7.dp)).padding(6.dp)
            ) {
                Text("W  A  S  D\nSPACE  SHIFT  CTRL", color = Color.White, fontSize = 8.sp, lineHeight = 10.sp)
            }
            Box(
                Modifier.offset(
                    x = (maxWidth * (networkX / 100f)).coerceAtMost((maxWidth - 112.dp).coerceAtLeast(0.dp)),
                    y = (maxHeight * (networkY / 100f)).coerceAtMost((maxHeight - 22.dp).coerceAtLeast(0.dp))
                )
                    .pointerInput(previewWidthPx, previewHeightPx) {
                        var carryX = 0f
                        var carryY = 0f
                        detectDragGestures { change, amount ->
                            change.consume()
                            carryX += amount.x / previewWidthPx * 100f
                            carryY += amount.y / previewHeightPx * 100f
                            val deltaX = carryX.toInt()
                            val deltaY = carryY.toInt()
                            carryX -= deltaX
                            carryY -= deltaY
                            if (deltaX != 0 || deltaY != 0) {
                                val position = latestNetworkPosition.value
                                networkX = (position.first + deltaX).coerceIn(0, 90)
                                networkY = (position.second + deltaY).coerceIn(0, 90)
                            }
                        }
                    }
                    .graphicsLayer { scaleX = networkPreviewScale; scaleY = networkPreviewScale; alpha = previewAlpha }
                    .background(BLFeatureColors.Nested, RoundedCornerShape(7.dp)).padding(6.dp)
            ) {
                Text("NETWORK  42 ms", color = Color.White, fontSize = 8.sp)
            }
            Box(
                Modifier.offset(x = cpuLeft, y = cpuTop)
                    .size(width = cpuWidthDp, height = cpuHeightDp)
                    .pointerInput(previewWidthPx, previewHeightPx) {
                        var carryX = 0f
                        var carryY = 0f
                        detectDragGestures { change, amount ->
                            change.consume()
                            carryX += amount.x / previewWidthPx * 100f
                            carryY += amount.y / previewHeightPx * 100f
                            val deltaX = carryX.toInt()
                            val deltaY = carryY.toInt()
                            carryX -= deltaX
                            carryY -= deltaY
                            if (deltaX != 0 || deltaY != 0) {
                                val position = latestCpuPosition.value
                                cpuX = (position.first + deltaX).coerceIn(0, 100)
                                cpuY = (position.second + deltaY).coerceIn(0, 100)
                            }
                        }
                    }
                    .clip(RoundedCornerShape(7.dp))
                    .background(Color(0xFF303943))
                    .border(1.dp, BLFeatureColors.Border.copy(alpha = 0.50f), RoundedCornerShape(7.dp))
                    .padding(6.dp)
            ) {
                Column(verticalArrangement = Arrangement.spacedBy(3.dp)) {
                    Text("CPU / FPS", color = Color.White, fontSize = 9.sp, fontWeight = FontWeight.Bold)
                    Text("60 FPS  •  CPU 42%", color = Color.White.copy(alpha = 0.80f), fontSize = 8.sp)
                }
            }
        }

        Text("CPU / FPS MONITOR", color = BLFeatureColors.Primary, fontSize = 10.sp, fontWeight = FontWeight.Bold)
        HudSlider("Положение по горизонтали", cpuX, 0..100) { cpuX = it }
        HudSlider("Положение по вертикали", cpuY, 0..100) { cpuY = it }
        HudSlider("Ширина", cpuWidth, 180..360) { cpuWidth = it }
        HudSlider("Высота", cpuHeight, 58..180) { cpuHeight = it }

        Text("CPS COUNTER", color = BLFeatureColors.Primary, fontSize = 10.sp, fontWeight = FontWeight.Bold)
        HudSlider("По горизонтали", cpsX, 0..90) { cpsX = it }
        HudSlider("По вертикали", cpsY, 0..90) { cpsY = it }
        HudSlider("Размер", cpsScale, 60..180) { cpsScale = it }

        Text("KEYSTROKES HUD", color = BLFeatureColors.Primary, fontSize = 10.sp, fontWeight = FontWeight.Bold)
        HudSlider("По горизонтали", keysX, 0..90) { keysX = it }
        HudSlider("По вертикали", keysY, 0..90) { keysY = it }
        HudSlider("Размер", keysScale, 60..180) { keysScale = it }

        Text("NETWORK HUD", color = BLFeatureColors.Primary, fontSize = 10.sp, fontWeight = FontWeight.Bold)
        HudSlider("По горизонтали", networkX, 0..90) { networkX = it }
        HudSlider("По вертикали", networkY, 0..90) { networkY = it }
        HudSlider("Размер", networkScale, 60..180) { networkScale = it }

        HudSlider("Прозрачность всех элементов", opacity, 25..100) { opacity = it }
        Button(
            onClick = {
                BLFeaturePrefs.update(context) {
                    it.copy(
                        cpsXPercent = cpsX, cpsYPercent = cpsY,
                        keysXPercent = keysX, keysYPercent = keysY,
                        networkXPercent = networkX, networkYPercent = networkY,
                        cpsScalePercent = cpsScale, keysScalePercent = keysScale,
                        networkScalePercent = networkScale, hudOpacityPercent = opacity
                    )
                }
                val storedCpu = ControlLayoutManager.buttons.value.firstOrNull {
                    it.isSystem && it.systemAction == "FPS"
                }
                val cpuTemplate = storedCpu ?: cpuButton
                cpuTemplate?.let {
                    val updatedCpu = it.copy(
                        xPercent = cpuX.toFloat(),
                        yPercent = cpuY.toFloat(),
                        widthDp = cpuWidth,
                        heightDp = cpuHeight
                    )
                    if (storedCpu != null) {
                        ControlLayoutManager.updateButton(context, updatedCpu)
                    } else {
                        ControlLayoutManager.addButton(context, updatedCpu)
                    }
                }
            },
            modifier = Modifier.fillMaxWidth(),
            colors = ButtonDefaults.buttonColors(
                containerColor = Color(0xFF353D47), contentColor = Color.White
            ),
            shape = RoundedCornerShape(11.dp)
        ) {
            Text("Сохранить расположение и размеры HUD", fontSize = 11.sp, fontWeight = FontWeight.Bold)
        }
    }
}
'''
hud_editor = hud_editor.replace(".pointerInput(cpsX, cpsY, previewWidthPx, previewHeightPx)", ".pointerInput(previewWidthPx, previewHeightPx)")
hud_editor = hud_editor.replace(".pointerInput(keysX, keysY, previewWidthPx, previewHeightPx)", ".pointerInput(previewWidthPx, previewHeightPx)")
hud_editor = hud_editor.replace(".pointerInput(networkX, networkY, previewWidthPx, previewHeightPx)", ".pointerInput(previewWidthPx, previewHeightPx)")
hud_editor = hud_editor.replace(".pointerInput(cpuX, cpuY, previewWidthPx, previewHeightPx)", ".pointerInput(previewWidthPx, previewHeightPx)")
features = features[:start] + hud_editor + features[end:]
write("ui/screens/BLFeaturesScreen.kt", features)

# 8) Fail the build if any requested integration is only partially present.
checks = {
    "ui/screens/BLHomeScene.kt": ("BLNavigationMenu(",),
    "ui/components/NuxComponents.kt": ("resolvedBackground", "normalizedBrightFill"),
    "ui/screens/BLFeaturesScreen.kt": (
        "CPU / FPS MONITOR", "ControlLayoutManager.updateButton", "detectDragGestures",
        "cpsScale", "keysScale", "networkScale", "Сохранить расположение и размеры HUD"
    ),
    "ui/control/BLFeaturesOverlay.kt": (
        "minecraftServerStatusPing(endpoint)", "statusWriteVarInt", "MINECRAFT STATUS RTT"
    ),
    "ui/dialogs/NuxDownloadProgressDialog.kt": (
        "rememberUpdatedState", "lastProgressAt", "ОСТАЛОСЬ", "effectiveSpeed = sampledSpeed"
    )
}
for rel, tokens in checks.items():
    text = read(rel)
    for token in tokens:
        if token not in text:
            raise SystemExit("1.0.51 source verification failed in " + rel + ": missing " + token)
if read("ui/screens/DashboardScreen.kt").count("BLNavigationMenu(") != 0:
    raise SystemExit("Duplicate hamburger remains in an inner screen.")
if read("ui/screens/BLHomeScene.kt").count("BLNavigationMenu(") != 1:
    raise SystemExit("Home must contain exactly one hamburger.")
if "versionCode = 1000051" not in gradle or '<string name="app_name">BL-Client</string>' not in strings:
    raise SystemExit("1.0.51 stable version/package mismatch.")
if 'applicationId = "com.bountygaming.blclient"' not in gradle or 'applicationId = "com.bountygaming.blclient.test"' in gradle:
    raise SystemExit("1.0.51 must use the stable BL-Client package.")
if "<monochrome" in icon_xml or manifest.count('@mipmap/bl_client_launcher_icon') < 6:
    raise SystemExit("Red launcher icon resource/manifest verification failed.")

print(
    "BL-Client 1.0.51 stable: one Home hamburger; no inner menu; darkened action buttons; "
    "unthemed red icon; stable rolling download ETA; Minecraft status ping in ms; "
    "draggable CPU/FPS/CPS/Keystrokes/Network HUD editor; isolated TEST package."
)
