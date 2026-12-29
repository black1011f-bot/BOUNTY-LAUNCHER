#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0: game-entry loading screen, Liquid Glass and animated real stages."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "third_party/AmberLauncher/app/src/main/java/com/israadev/nuxlauncher"

def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"Required source is missing: {path}")
    return path.read_text(encoding="utf-8")

def add_import(source: str, package: str) -> str:
    line = "import " + package
    if line in source:
        return source
    first = source.find("\n")
    if first < 0:
        raise SystemExit("Cannot add import to malformed Kotlin source.")
    return source[:first + 1] + "\n" + line + "\n" + source[first + 1:]

loading = JAVA / "ui/components/GameLoadingOverlay.kt"
s = require(loading)

# This is the overlay shown after Play, while the Java/Minecraft process starts.
# Always use exactly one of the user's photos here (the primary wallpaper), not the old
# generated loading art or a second image layered over it. Keep the image blurred behind glass.
video_pattern = re.compile(
    r"(?ms)^        if \(sharedVideoFile\.isFile\) \{\n.*?^        \}\n"
)
if "sharedVideoFile.isFile" in s:
    s, count = video_pattern.subn(
        """        Image(
            painter = painterResource(id = R.drawable.bounty_background_primary),
            contentDescription = "Фон загрузки BOUNTY CLIENT",
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize().blur(3.dp)
        )
        Box(
            modifier = Modifier.fillMaxSize().background(
                Brush.verticalGradient(
                    listOf(
                        Color(0x42050A12),
                        Color(0x65070E18),
                        Color(0x82050A12)
                    )
                )
            )
        )
""",
        s,
        count=1
    )
    if count != 1:
        raise SystemExit("Could not replace the game-loading video/poster layer with the user's wallpaper.")
elif "R.drawable.bounty_background_primary" not in s:
    raise SystemExit("Game-loading screen has no verified BOUNTY wallpaper layer.")

# Keep the stage label in Russian and infer it from the real latest launcher/game log.
# No fabricated percentage: the launch overlay has no reliable overall byte/phase total.
# Earlier theme passes can rename or rewrite the legacy AmberUi aliases.
# Normalize the local values by declaration name; if a previous patch removed
# them, define them in the composable scope before the loading container.
missing_palette_values = []
for name, color in (
    ("accent", "Color(0xFF78B8DE)"),
    ("accentSoft", "Color(0xFFEAF8FF)"),
):
    pattern = re.compile(r"(?m)^([ \t]*)val\s+" + re.escape(name) + r"\s*=.*$")
    match = pattern.search(s)
    if match:
        s = pattern.sub(lambda m: m.group(1) + "val " + name + " = " + color, s, count=1)
    else:
        missing_palette_values.append("    val " + name + " = " + color)

if missing_palette_values:
    container_anchor = "    BoxWithConstraints("
    if s.count(container_anchor) != 1:
        raise SystemExit("Cannot locate the game-loading container for the cyan progress palette.")
    s = s.replace(container_anchor, "\n".join(missing_palette_values) + "\n" + container_anchor, 1)

if "val accent = Color(0xFF78B8DE)" not in s or "val accentSoft = Color(0xFFEAF8FF)" not in s:
    raise SystemExit("The game-loading cyan palette could not be verified.")

start = s.find(
    "        Column(\n            modifier = Modifier.align(Alignment.Center)"
)
close_marker = "        if (showClose) {"
end = s.find(close_marker, start + 1) if start >= 0 else -1
new_content = """        val screenHeight = maxHeight.value
        val titleSize = (screenHeight * 0.085f).coerceIn(24f, 44f).sp
        val logSize = (screenHeight * 0.038f).coerceIn(12f, 17f).sp
        val labelSize = (screenHeight * 0.03f).coerceIn(10f, 13f).sp
        val barHeight = (screenHeight * 0.018f).coerceIn(6f, 8f).dp
        val edge = (screenHeight * 0.05f).coerceIn(14f, 24f).dp
        val closeSize = 42.dp
        val stage = resolveBountyLoadingStage(latestLog)
        val glassTransition = rememberInfiniteTransition(label = "bounty-game-loading-glass")
        val glassSheen by glassTransition.animateFloat(
            initialValue = -0.35f,
            targetValue = 1.35f,
            animationSpec = infiniteRepeatable(
                animation = tween(5600, easing = LinearEasing),
                repeatMode = RepeatMode.Restart
            ),
            label = "bounty-game-loading-sheen"
        )
        val statusPulse by glassTransition.animateFloat(
            initialValue = 0.42f,
            targetValue = 1f,
            animationSpec = infiniteRepeatable(
                animation = tween(900, easing = LinearEasing),
                repeatMode = RepeatMode.Reverse
            ),
            label = "bounty-game-loading-status-pulse"
        )

        Column(
            modifier = Modifier
                .align(Alignment.Center)
                .widthIn(max = 660.dp)
                .fillMaxWidth()
                .verticalScroll(rememberScrollState())
                .padding(start = edge, end = edge, top = closeSize + edge, bottom = edge),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(edge * 0.36f)
        ) {
            Text(
                text = instanceName,
                color = Color.White,
                fontWeight = FontWeight.Black,
                fontSize = titleSize,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                textAlign = TextAlign.Center
            )
            if (mcVersion.isNotBlank() || loaderLabel.isNotBlank()) {
                Row(
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    if (mcVersion.isNotBlank()) BountyLoadingPill(mcVersion)
                    if (loaderLabel.isNotBlank()) BountyLoadingPill(loaderLabel)
                }
            }

            val cardShape = RoundedCornerShape(24.dp)
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .shadow(26.dp, cardShape, clip = false)
                    .clip(cardShape)
                    .background(
                        Brush.verticalGradient(
                            listOf(
                                Color(0xB8324B60),
                                Color(0xA91A2C3D),
                                Color(0xB8152432)
                            )
                        ),
                        cardShape
                    )
                    .border(
                        1.dp,
                        Brush.linearGradient(
                            listOf(
                                Color.White.copy(alpha = 0.58f),
                                Color(0xFF9BDFFF).copy(alpha = 0.22f),
                                Color.White.copy(alpha = 0.30f)
                            )
                        ),
                        cardShape
                    )
                    .drawBehind {
                        val x = size.width * glassSheen
                        drawRect(
                            brush = Brush.linearGradient(
                                colors = listOf(
                                    Color.Transparent,
                                    Color.White.copy(alpha = 0.035f),
                                    Color(0xFF9BDFFF).copy(alpha = 0.11f),
                                    Color.White.copy(alpha = 0.055f),
                                    Color.Transparent
                                ),
                                start = Offset(x - size.width * 0.34f, 0f),
                                end = Offset(x + size.width * 0.34f, size.height)
                            )
                        )
                    }
                    .padding(horizontal = 20.dp, vertical = 20.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(11.dp)
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.Center,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Box(
                        modifier = Modifier
                            .size(8.dp)
                            .background(Color(0xFF9BE2FF).copy(alpha = statusPulse), CircleShape)
                    )
                    Spacer(Modifier.width(9.dp))
                    Text(
                        text = "MINECRAFT JAVA EDITION",
                        color = Color.White.copy(alpha = 0.76f),
                        fontSize = labelSize,
                        fontWeight = FontWeight.Bold,
                        letterSpacing = 1.7.sp,
                        maxLines = 1
                    )
                }

                Text(
                    text = "ЗАГРУЗКА MINECRAFT",
                    color = Color.White,
                    fontSize = (screenHeight * 0.052f).coerceIn(17f, 25f).sp,
                    fontWeight = FontWeight.Black,
                    letterSpacing = 0.8.sp,
                    textAlign = TextAlign.Center
                )

                androidx.compose.animation.AnimatedContent(
                    targetState = stage,
                    transitionSpec = {
                        (fadeIn(tween(240)) + slideInVertically(tween(240)) { it / 6 }) togetherWith
                            (fadeOut(tween(160)) + slideOutVertically(tween(160)) { -it / 6 })
                    },
                    label = "bounty-loading-stage-transition"
                ) { currentStage ->
                    Column(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(4.dp)
                    ) {
                        Text(
                            text = currentStage.title,
                            color = Color(0xFFEAF8FF),
                            fontSize = logSize,
                            fontWeight = FontWeight.ExtraBold,
                            letterSpacing = 0.5.sp,
                            textAlign = TextAlign.Center
                        )
                        Text(
                            text = currentStage.detail,
                            color = Color.White.copy(alpha = 0.78f),
                            fontSize = labelSize,
                            lineHeight = (labelSize.value * 1.45f).sp,
                            fontWeight = FontWeight.Medium,
                            textAlign = TextAlign.Center,
                            maxLines = 2,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                }

                BountyGameLoadingBar(
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(barHeight.coerceAtLeast(7.dp))
                )

                Text(
                    text = "Не закрывай клиент — Minecraft ещё запускается",
                    color = Color.White.copy(alpha = 0.62f),
                    fontSize = labelSize,
                    fontWeight = FontWeight.Medium,
                    textAlign = TextAlign.Center
                )
            }
        }
"""
if start < 0 or end < 0 or end <= start:
    raise SystemExit(
        "Cannot locate the generated BOUNTY loading card. "
        f"center_column={start}, close_button={end}, first_column={s.find('        Column(')}"
    )
s = s[:start] + new_content + s[end:]

# Keep the original close action and update only the small footer label.
s = s.replace("BL-CLIENT  •  MINECRAFT JAVA", "BOUNTY CLIENT  •  MINECRAFT JAVA")

s = add_import(s, "androidx.compose.foundation.rememberScrollState")
s = add_import(s, "androidx.compose.foundation.verticalScroll")
s = add_import(s, "androidx.compose.ui.draw.drawBehind")
s = add_import(s, "androidx.compose.ui.text.style.TextAlign")

for package in (
    "androidx.compose.animation.AnimatedContent",
    "androidx.compose.animation.fadeIn",
    "androidx.compose.animation.fadeOut",
    "androidx.compose.animation.slideInVertically",
    "androidx.compose.animation.slideOutVertically",
    "androidx.compose.animation.togetherWith",
    "androidx.compose.animation.core.LinearEasing",
    "androidx.compose.animation.core.RepeatMode",
    "androidx.compose.animation.core.animateFloat",
    "androidx.compose.animation.core.infiniteRepeatable",
    "androidx.compose.animation.core.rememberInfiniteTransition",
    "androidx.compose.animation.core.tween",
    "androidx.compose.runtime.getValue",
    "androidx.compose.ui.draw.blur",
    "androidx.compose.ui.draw.shadow",
    "androidx.compose.ui.geometry.CornerRadius",
    "androidx.compose.ui.geometry.Offset",
    "androidx.compose.ui.geometry.Size",
    "androidx.compose.foundation.Canvas",
    "androidx.compose.foundation.Image",
    "androidx.compose.ui.layout.ContentScale",
    "androidx.compose.ui.res.painterResource",
    "com.israadev.nuxlauncher.R",
):
    s = add_import(s, package)

# Add a genuine indeterminate cyan loading animation. It never pretends to show a percent.
# Add the animated loading stages and bar before GameLoadingOverlay. The 1.0.49
# migration generates a standalone full-screen BOUNTY composable, so it has no
# old LoadingPill comment to use as an insertion anchor.
stage_helpers = """private data class BountyLoadingStage(
    val title: String,
    val detail: String
)

private fun resolveBountyLoadingStage(latestLog: String): BountyLoadingStage {
    val line = latestLog.lowercase()
    return when {
        listOf("runtime", "java", "jvm", "jre").any { it in line } ->
            BountyLoadingStage("ПОДГОТОВКА JAVA", "Запускаем среду Java для Minecraft.")
        listOf("forge", "fabric", "quilt", "mixin", "mod loader", "мод").any { it in line } ->
            BountyLoadingStage("ЗАГРУЗКА ЗАГРУЗЧИКА МОДОВ", "Подключаем выбранный загрузчик и модификации.")
        listOf("asset", "resource", "texture", "sound", "font", "lang", "ресурс").any { it in line } ->
            BountyLoadingStage("ЗАГРУЗКА РЕСУРСОВ", "Подготавливаем текстуры, звуки и игровые файлы.")
        listOf("lwjgl", "opengl", "glfw", "renderer", "shader", "graphics", "gpu", "граф").any { it in line } ->
            BountyLoadingStage("ИНИЦИАЛИЗАЦИЯ ГРАФИКИ", "Настраиваем графический движок и отображение.")
        listOf("window", "display", "surface", "окно").any { it in line } ->
            BountyLoadingStage("ПОДГОТОВКА ИГРОВОГО ОКНА", "Создаём игровое окно и подготавливаем экран.")
        listOf("minecraft", "client", "launch", "starting", "bootstrap", "main", "запуск").any { it in line } ->
            BountyLoadingStage("ЗАПУСК MINECRAFT", "Загружаем клиент и завершаем подготовку игры.")
        else ->
            BountyLoadingStage("ПОДГОТОВКА MINECRAFT", "Инициализируем игру. Следующий этап появится автоматически.")
    }
}

@Composable
private fun BountyLoadingPill(value: String) {
    Box(
        modifier = Modifier
            .clip(CircleShape)
            .background(Color(0x333C83B2))
            .border(1.dp, Color(0x779BDFFF), CircleShape)
            .padding(horizontal = 11.dp, vertical = 4.dp)
    ) {
        Text(
            value,
            color = Color(0xFFEAF8FF),
            fontSize = 11.sp,
            fontWeight = FontWeight.SemiBold,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis
        )
    }
}

@Composable
private fun BountyGameLoadingBar(modifier: Modifier = Modifier) {
    val transition = rememberInfiniteTransition(label = "bounty-game-loading-bar")
    val position by transition.animateFloat(
        initialValue = 0f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(
            animation = tween(1450, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "bounty-game-loading-bar-position"
    )
    val glow by transition.animateFloat(
        initialValue = 0.45f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(
            animation = tween(900, easing = LinearEasing),
            repeatMode = RepeatMode.Reverse
        ),
        label = "bounty-game-loading-bar-glow"
    )
    Canvas(modifier = modifier) {
        val radius = CornerRadius(size.height / 2f, size.height / 2f)
        drawRoundRect(
            color = Color.White.copy(alpha = 0.13f),
            cornerRadius = radius
        )
        val segmentWidth = size.width * 0.30f
        val x = (size.width + segmentWidth) * position - segmentWidth
        drawRoundRect(
            brush = Brush.linearGradient(
                colors = listOf(
                    Color.Transparent,
                    Color(0xFF5EB5E5).copy(alpha = glow),
                    Color(0xFFEAF8FF),
                    Color(0xFF83D3F7).copy(alpha = glow),
                    Color.Transparent
                ),
                start = Offset(x, 0f),
                end = Offset(x + segmentWidth, size.height)
            ),
            topLeft = Offset(x, 0f),
            size = Size(segmentWidth, size.height),
            cornerRadius = radius
        )
    }
}

"""
function_marker = "@Composable\nfun GameLoadingOverlay("
if "private fun resolveBountyLoadingStage(" not in s:
    if s.count(function_marker) != 1:
        raise SystemExit("Cannot locate the generated BOUNTY GameLoadingOverlay declaration.")
    s = s.replace(function_marker, stage_helpers + function_marker, 1)

loading.write_text(s, encoding="utf-8")

for token in (
    "R.drawable.bounty_background_primary",
    "ЗАГРУЗКА MINECRAFT",
    "resolveBountyLoadingStage(latestLog)",
    "bounty-loading-stage-transition",
    "BountyGameLoadingBar(",
    "Color(0xFF78B8DE)",
    ".shadow(26.dp",
    "glassSheen"
):
    if token not in s:
        raise SystemExit("Game-loading Liquid Glass validation failed: " + token)

print("BOUNTY CLIENT 1.2.0: Minecraft startup overlay now uses the user's primary wallpaper, frosted glass, animated stage messages derived from live logs, and a cyan indeterminate progress animation (no fake percentage).")
