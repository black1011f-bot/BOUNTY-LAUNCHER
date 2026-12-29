#!/usr/bin/env python3
"""BL-Client 1.0.32 TEST: replace the home wallpaper with a native animated pixel-eye scene.

The supplied eye image is a visual reference only. The APK contains no copy of that
photo/GIF/video: the eyes, glow, highlights and particles are drawn by Jetpack Compose.
"""
from pathlib import Path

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
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding="utf-8")

def matching_call_end(src: str, open_paren: int) -> int:
    """Return the matching ')' while ignoring Kotlin strings and comments."""
    depth = 0
    i = open_paren
    state = "code"
    escaped = False
    while i < len(src):
        ch = src[i]
        nxt = src[i + 1] if i + 1 < len(src) else ""
        if state == "line_comment":
            if ch == "\n":
                state = "code"
        elif state == "block_comment":
            if ch == "*" and nxt == "/":
                state = "code"
                i += 1
        elif state == "string":
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                state = "code"
        elif state == "char":
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == "'":
                state = "code"
        else:
            if ch == "/" and nxt == "/":
                state = "line_comment"
                i += 1
            elif ch == "/" and nxt == "*":
                state = "block_comment"
                i += 1
            elif ch == '"':
                state = "string"
            elif ch == "'":
                state = "char"
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    return i + 1
        i += 1
    raise SystemExit("Could not find the closing parenthesis for the home background Image().")

version_file = ROOT / "BL_CLIENT_VERSION"
version = version_file.read_text(encoding="utf-8").strip()
if version not in {"1.0.32", "1.0.33", "1.0.34", "1.2.01"}:
    raise SystemExit(f"Unsupported BL_CLIENT_VERSION for animated-eyes compatibility patch: {version!r}")

home_rel = "ui/screens/BLHomeScene.kt"
home = read(home_rel)
reference = "R.drawable.bl_home_background"
if home.count(reference) == 0:
    # Current BOUNTY home is intentionally transparent because DashboardScreen owns
    # the shared video layer behind all launcher tabs. The historical pixel-eye scene
    # must not be injected here: it would cover the user's anime video background.
    if "Общий анимированный фон рисуется DashboardScreen под всеми разделами." not in home:
        raise SystemExit(
            "Home wallpaper is absent, but no shared video-background owner was found. "
            "Refusing to insert a legacy background."
        )
    print("BL-Client 1.0.32 legacy eye-background patch skipped: shared video background already owns the home screen.")
    raise SystemExit(0)
if home.count(reference) != 1:
    raise SystemExit(
        "Expected at most one legacy home wallpaper reference "
        f"({reference}); found {home.count(reference)}. No UI was changed."
    )

reference_pos = home.index(reference)
image_matches = list(__import__("re").finditer(r"\bImage\s*\(", home[:reference_pos]))
if not image_matches:
    raise SystemExit("Could not locate the Image() that renders bl_home_background.")
image_match = image_matches[-1]
open_paren = home.find("(", image_match.start())
call_end = matching_call_end(home, open_paren)
image_call = home[image_match.start():call_end]
if reference not in image_call:
    raise SystemExit("The nearest Image() is not the home wallpaper Image(); refusing to patch.")

replacement = "BLAnimatedEyesBackground(modifier = Modifier.fillMaxSize())"
home = home[:image_match.start()] + replacement + home[call_end:]
if "BLAnimatedEyesBackground(modifier = Modifier.fillMaxSize())" not in home:
    raise SystemExit("Animated eye background replacement was not applied.")
if reference in home:
    raise SystemExit("The static home wallpaper is still referenced after replacement.")
write(home_rel, home)

# Remove the old still home wallpaper from the packaged Android resources.
# Other section backgrounds (FPS, Settings, loading) are deliberately left untouched.
res_root = APP / "src/main/res"
removed_home_assets = []
if res_root.is_dir():
    for candidate in res_root.rglob("bl_home_background.*"):
        if candidate.is_file():
            candidate.unlink()
            removed_home_assets.append(str(candidate.relative_to(APP)))

eyes_source = r'''package com.israadev.nuxlauncher.ui.screens

import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.DrawScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlin.math.PI
import kotlin.math.max
import kotlin.math.sin

private data class BLEyeParticle(
    val x: Float,
    val y: Float,
    val size: Float,
    val phase: Float,
    val drift: Float
)

/**
 * Native full-screen home background. The visual is drawn from vector primitives;
 * no reference photograph, GIF, video, or pre-rendered eye texture is packaged.
 */
@Composable
internal fun BLAnimatedEyesBackground(modifier: Modifier = Modifier) {
    var leftBlink by remember { mutableStateOf(false) }
    var rightBlink by remember { mutableStateOf(false) }

    // One eye blinks after 10 seconds, the other 10 seconds later, then the cycle repeats.
    LaunchedEffect(Unit) {
        while (isActive) {
            delay(10_000L)
            leftBlink = true
            delay(145L)
            leftBlink = false
            delay(10_000L)
            rightBlink = true
            delay(145L)
            rightBlink = false
        }
    }

    val leftOpen by animateFloatAsState(
        targetValue = if (leftBlink) 0.035f else 1f,
        animationSpec = tween(durationMillis = 145, easing = FastOutSlowInEasing)
    )
    val rightOpen by animateFloatAsState(
        targetValue = if (rightBlink) 0.035f else 1f,
        animationSpec = tween(durationMillis = 145, easing = FastOutSlowInEasing)
    )

    val animation = rememberInfiniteTransition()
    val glowPulse by animation.animateFloat(
        initialValue = 0.82f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 2_650, easing = LinearEasing),
            repeatMode = RepeatMode.Reverse
        )
    )
    val particlePhase by animation.animateFloat(
        initialValue = 0f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 6_800, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        )
    )

    val particles = remember {
        listOf(
            BLEyeParticle(0.205f, 0.337f, 4.0f, 0.04f, 0.70f),
            BLEyeParticle(0.224f, 0.405f, 3.2f, 0.18f, 0.45f),
            BLEyeParticle(0.245f, 0.480f, 5.0f, 0.37f, 0.60f),
            BLEyeParticle(0.267f, 0.302f, 3.0f, 0.52f, 0.55f),
            BLEyeParticle(0.291f, 0.540f, 4.2f, 0.66f, 0.35f),
            BLEyeParticle(0.312f, 0.317f, 3.4f, 0.80f, 0.50f),
            BLEyeParticle(0.337f, 0.505f, 3.0f, 0.93f, 0.55f),
            BLEyeParticle(0.369f, 0.292f, 4.4f, 0.12f, 0.40f),
            BLEyeParticle(0.393f, 0.550f, 3.2f, 0.29f, 0.50f),
            BLEyeParticle(0.415f, 0.346f, 2.7f, 0.47f, 0.30f),
            BLEyeParticle(0.585f, 0.331f, 3.3f, 0.61f, 0.45f),
            BLEyeParticle(0.608f, 0.536f, 4.4f, 0.76f, 0.55f),
            BLEyeParticle(0.631f, 0.306f, 3.0f, 0.89f, 0.38f),
            BLEyeParticle(0.658f, 0.500f, 4.8f, 0.08f, 0.60f),
            BLEyeParticle(0.681f, 0.329f, 3.1f, 0.23f, 0.42f),
            BLEyeParticle(0.705f, 0.548f, 3.8f, 0.41f, 0.50f),
            BLEyeParticle(0.728f, 0.389f, 4.2f, 0.57f, 0.35f),
            BLEyeParticle(0.753f, 0.465f, 2.8f, 0.72f, 0.55f),
            BLEyeParticle(0.182f, 0.455f, 2.8f, 0.86f, 0.40f),
            BLEyeParticle(0.790f, 0.354f, 3.5f, 0.32f, 0.42f),
            BLEyeParticle(0.447f, 0.322f, 2.6f, 0.51f, 0.32f),
            BLEyeParticle(0.552f, 0.556f, 3.0f, 0.68f, 0.38f)
        )
    }

    Canvas(modifier = modifier) {
        drawRect(Color(0xFF000000))

        val eyeWidth = minOf(size.width * 0.205f, size.height * 0.52f)
        val eyeHeight = eyeWidth * 0.32f
        val eyeGap = eyeWidth * 0.62f
        val allEyesWidth = eyeWidth * 2f + eyeGap
        val leftX = (size.width - allEyesWidth) * 0.5f
        val rightX = leftX + eyeWidth + eyeGap
        val eyeCenterY = size.height * 0.425f

        // Atmospheric violet haze is kept behind the crisp pixel geometry.
        drawEyeGlow(leftX, eyeCenterY, eyeWidth, eyeHeight, glowPulse)
        drawEyeGlow(rightX, eyeCenterY, eyeWidth, eyeHeight, glowPulse * 0.98f)

        // Small square particles drift and shimmer continuously around the eyes.
        particles.forEach { particle ->
            val t = (particlePhase + particle.phase) % 1f
            val wave = (sin((t * 2.0f * PI).toFloat()) + 1f) * 0.5f
            val x = size.width * particle.x +
                sin(((t + particle.phase) * 2.0f * PI).toFloat()) * size.width * 0.004f
            val y = size.height * particle.y - t * size.height * 0.030f * particle.drift
            val alpha = (0.13f + wave * 0.48f) * glowPulse
            val s = particle.size * (0.72f + wave * 0.45f)
            drawRect(
                color = Color(0xFFB20AFF).copy(alpha = alpha.coerceIn(0f, 0.72f)),
                topLeft = Offset(x, y),
                size = Size(s, s)
            )
            if (wave > 0.78f) {
                drawRect(
                    color = Color(0xFFF2C8FF).copy(alpha = (alpha * 0.55f).coerceIn(0f, 0.45f)),
                    topLeft = Offset(x + s * 1.25f, y - s * 0.6f),
                    size = Size(max(1f, s * 0.48f), max(1f, s * 0.48f))
                )
            }
        }

        // The three bright pixel panels make each eye match the supplied reference.
        drawPixelEye(leftX, eyeCenterY, eyeWidth, eyeHeight, leftOpen, glowPulse)
        drawPixelEye(rightX, eyeCenterY, eyeWidth, eyeHeight, rightOpen, glowPulse)
    }
}

private fun DrawScope.drawEyeGlow(
    left: Float,
    centerY: Float,
    width: Float,
    height: Float,
    pulse: Float
) {
    val glowSize = Size(width * 2.0f, height * 4.8f)
    val glowTopLeft = Offset(left - width * 0.5f, centerY - glowSize.height * 0.5f)
    drawOval(
        brush = Brush.radialGradient(
            colors = listOf(
                Color(0xFFE000FF).copy(alpha = 0.25f * pulse),
                Color(0xFF9A00FF).copy(alpha = 0.16f * pulse),
                Color(0xFF5C00C8).copy(alpha = 0.075f * pulse),
                Color.Transparent
            ),
            center = Offset(left + width * 0.5f, centerY),
            radius = width * 1.18f
        ),
        topLeft = glowTopLeft,
        size = glowSize
    )
}

private fun DrawScope.drawPixelEye(
    left: Float,
    centerY: Float,
    width: Float,
    fullHeight: Float,
    openAmount: Float,
    pulse: Float
) {
    val height = max(2.2f, fullHeight * openAmount)
    val top = centerY - height * 0.5f
    val unit = width * 0.335f
    val middle = width - unit * 2f

    // Deep-purple pixel outline and a faint lower glow.
    val outline = max(1.5f, width * 0.012f)
    drawRect(
        color = Color(0xFF8B00E8).copy(alpha = 0.76f * pulse),
        topLeft = Offset(left - outline, top - outline),
        size = Size(width + outline * 2f, height + outline * 2f)
    )

    drawRect(
        color = Color(0xFFEAD8FF).copy(alpha = 0.98f),
        topLeft = Offset(left, top),
        size = Size(unit, height)
    )
    drawRect(
        color = Color(0xFFE000F7).copy(alpha = 0.99f),
        topLeft = Offset(left + unit, top),
        size = Size(middle, height)
    )
    drawRect(
        color = Color(0xFFF5E7FF).copy(alpha = 0.99f),
        topLeft = Offset(left + unit + middle, top),
        size = Size(unit, height)
    )

    // Tiny white reflection and a bright magenta core, both pixel-aligned.
    if (openAmount > 0.18f) {
        drawRect(
            color = Color.White.copy(alpha = 0.90f * pulse),
            topLeft = Offset(left + width * 0.385f, top + height * 0.085f),
            size = Size(width * 0.075f, max(1.2f, height * 0.055f))
        )
        drawRect(
            color = Color(0xFFFF8BFF).copy(alpha = 0.34f * pulse),
            topLeft = Offset(left + width * 0.47f, top + height * 0.18f),
            size = Size(width * 0.10f, max(1f, height * 0.045f))
        )
    }

    // Fine bright edge gives the blink a visible, smooth closing trace.
    drawRect(
        color = Color(0xFFFFB8FF).copy(alpha = 0.55f * pulse),
        topLeft = Offset(left, centerY - max(1f, height * 0.035f) * 0.5f),
        size = Size(width, max(1f, height * 0.035f))
    )
}
'''
write("ui/screens/BLAnimatedEyesBackground.kt", eyes_source)

# Hard guards: only the home wallpaper is swapped; existing controls/layout stay untouched.
if "BLAnimatedEyesBackground(modifier = Modifier.fillMaxSize())" not in home:
    raise SystemExit("Home scene does not contain the native animated-eye background.")
if "Играть" not in home or "Моды и текстурпаки" not in home:
    raise SystemExit("Existing home actions are missing; refusing the build.")
if "R.drawable.bl_home_background" in home:
    raise SystemExit("The supplied static home image is still referenced.")
print("BL-Client 1.0.32 TEST: native animated pixel eyes installed as the full-screen home background.")
