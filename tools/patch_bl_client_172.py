#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0: Liquid Glass crash recovery screen with the user's wallpaper."""
from pathlib import Path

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
        raise SystemExit("Cannot add import to malformed crash panel.")
    return source[:first + 1] + "\n" + line + "\n" + source[first + 1:]

panel = JAVA / "ui/components/AmberCrashPanel.kt"
s = require(panel)

# Background for both ErrorActivity and the in-launcher crash dialog.
# One exact user image only; blur is applied to the photo, not to the whole UI tree.
if "R.drawable.bounty_background_primary" not in s:
    opening = """    Column(
        modifier = modifier
            .fillMaxSize()
            .padding(horizontal = 20.dp, vertical = 16.dp)
    ) {"""
    replacement = """    val backgroundTransition = rememberInfiniteTransition(label = "bounty-recovery-background")
    val backgroundSheen by backgroundTransition.animateFloat(
        initialValue = -0.30f,
        targetValue = 1.30f,
        animationSpec = infiniteRepeatable(
            animation = tween(7600, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "bounty-recovery-background-sheen"
    )
    Box(modifier = modifier.fillMaxSize()) {
        Image(
            painter = painterResource(com.israadev.nuxlauncher.R.drawable.bounty_background_primary),
            contentDescription = "Фон восстановления BOUNTY CLIENT",
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize().blur(4.dp)
        )
        Box(
            modifier = Modifier.fillMaxSize().background(
                Brush.verticalGradient(
                    listOf(
                        Color(0x5C050B12),
                        Color(0x72070F18),
                        Color(0x85050B12)
                    )
                )
            )
        )
        Canvas(Modifier.fillMaxSize()) {
            val x = size.width * backgroundSheen
            drawRect(
                brush = Brush.linearGradient(
                    colors = listOf(
                        Color.Transparent,
                        Color.White.copy(alpha = 0.018f),
                        Color(0xFF9BDFFF).copy(alpha = 0.055f),
                        Color.Transparent
                    ),
                    start = Offset(x - size.width * 0.28f, 0f),
                    end = Offset(x + size.width * 0.28f, size.height)
                )
            )
        }
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(horizontal = 20.dp, vertical = 16.dp)
        ) {"""
    if s.count(opening) != 1:
        raise SystemExit("Cannot locate the crash/recovery screen root layout.")
    s = s.replace(opening, replacement, 1)
    end_anchor = """    }
}

@Composable
private fun CrashHeader("""
    end_replacement = """    }
    }
}

@Composable
private fun CrashHeader("""""
    end_replacement = """    }
    }
}

/** Kolom kiri: penjelasan crash (tab Penjelasan) atau isi log (tab Log). */"""
    if s.count(end_anchor) != 1:
        raise SystemExit("Cannot close the new recovery wallpaper layer safely.")
    s = s.replace(end_anchor, end_replacement, 1)

# Blue-silver accents replace the old red/yellow warning palette on this screen.
s = s.replace(".background(Amber.DangerTint)", ".background(Color(0x4478B8DE))", 1)
s = s.replace('AmberIcon("warning", 22.dp, Amber.Danger)', 'AmberIcon("warning", 22.dp, Color(0xFF9BDFFF))', 1)
s = s.replace(
    "color = if (source == CrashSource.LAUNCHER) Amber.Danger else Amber.Yellow,",
    "color = Color(0xFFEAF8FF),"
)
s = s.replace("color = Amber.Yellow, fontSize = 12.sp", "color = Color(0xFF9BDFFF), fontSize = 12.sp")

# Use translucent glass information boxes instead of the opaque Amber panels.
s = s.replace("AmberInfoBox {", "CrashGlassInfoBox {")
s = s.replace(".background(Amber.Fill)\n                .border(1.dp, Amber.Line, shape)",
              ".background(Color(0x8C1B2B3A), shape)\n                .border(1.dp, Color.White.copy(alpha = 0.20f), shape)")

# Apply glass controls throughout the crash/recovery panel without changing their callbacks.
s = s.replace("AmberButton(", "CrashGlassButton(")
s = s.replace(".background(Amber.Fill)\n                .border(1.dp, Amber.Line, corner)",
              ".background(Color(0x66283F54), corner)\n                .border(1.dp, Color.White.copy(alpha = 0.28f), corner)")
s = s.replace(".background(Amber.Line)", ".background(Color.White.copy(alpha = 0.18f))")

# Make the recovery suggestions themselves one distinct frosted-glass section.
old_recovery = """    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        CrashSectionTitle("Pemulihan cepat")"""
new_recovery = """    CrashGlassSurface(modifier = Modifier.fillMaxWidth()) {
        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            CrashSectionTitle("Pemulihan cepat")"""
if old_recovery in s:
    s = s.replace(old_recovery, new_recovery, 1)
    recovery_end = """        if (recovered.isNotEmpty()) {
            Text(text = RECOVERY_DONE, color = Color(0xFF9BDFFF), fontSize = 12.sp, lineHeight = 17.sp)
        }
    }
}"""
    recovery_end_new = """            if (recovered.isNotEmpty()) {
                Text(text = RECOVERY_DONE, color = Color(0xFF9BDFFF), fontSize = 12.sp, lineHeight = 17.sp)
            }
        }
    }
}"""
    if recovery_end in s:
        s = s.replace(recovery_end, recovery_end_new, 1)
    elif "CrashGlassSurface(modifier = Modifier.fillMaxWidth())" not in s:
        raise SystemExit("Cannot finish wrapping the quick-recovery section.")
elif "CrashGlassSurface(modifier = Modifier.fillMaxWidth())" not in s:
    raise SystemExit("Cannot locate the quick-recovery section.")

# Add the glass style to AI and developer-report sections too, so both panes feel consistent.
for function_name, title in (("AiSection", "Cari solusi dengan AI"), ("ReportSection", "Lapor ke pengembang")):
    marker = f"private fun {function_name}("
    start = s.find(marker)
    if start < 0:
        raise SystemExit(f"Missing crash panel section: {function_name}")
    body_start = s.find("    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {", start)
    if body_start < 0:
        raise SystemExit(f"Cannot locate {function_name} content column.")
    old_col = "    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {"
    new_col = "    CrashGlassSurface(modifier = Modifier.fillMaxWidth()) {\n        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {"
    s = s[:body_start] + s[body_start:].replace(old_col, new_col, 1)
    # Close the wrapper immediately before the function's closing brace.
    next_func = s.find("\n@Composable\nprivate fun ", body_start + len(new_col))
    if next_func < 0:
        raise SystemExit(f"Cannot find end of {function_name}.")
    segment = s[body_start:next_func]
    last = segment.rfind("\n    }\n}")
    if last < 0:
        raise SystemExit(f"Cannot close glass wrapper for {function_name}.")
    segment = segment[:last] + "\n        }\n    }\n}" + segment[last + len("\n    }\n}"):]
    s = s[:body_start] + segment + s[next_func:]

# Shared surface, info-box and button primitives are local to the recovery page.
helpers = """@Composable
private fun CrashGlassSurface(
    modifier: Modifier = Modifier,
    content: @Composable ColumnScope.() -> Unit
) {
    val transition = rememberInfiniteTransition(label = "bounty-recovery-card")
    val sheen by transition.animateFloat(
        initialValue = -0.35f,
        targetValue = 1.35f,
        animationSpec = infiniteRepeatable(
            animation = tween(6200, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "bounty-recovery-card-sheen"
    )
    val shape = RoundedCornerShape(18.dp)
    Column(
        modifier = modifier
            .fillMaxWidth()
            .shadow(20.dp, shape, clip = false)
            .clip(shape)
            .background(
                Brush.verticalGradient(
                    listOf(
                        Color(0xB82E485E),
                        Color(0xA91C3042),
                        Color(0xB51A2938)
                    )
                ),
                shape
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
                shape
            )
            .drawBehind {
                val x = size.width * sheen
                drawRect(
                    brush = Brush.linearGradient(
                        colors = listOf(
                            Color.Transparent,
                            Color.White.copy(alpha = 0.045f),
                            Color(0xFF9BDFFF).copy(alpha = 0.095f),
                            Color.Transparent
                        ),
                        start = Offset(x - size.width * 0.35f, 0f),
                        end = Offset(x + size.width * 0.35f, size.height)
                    )
                )
            }
            .padding(13.dp),
        content = content
    )
}

@Composable
private fun CrashGlassInfoBox(content: @Composable ColumnScope.() -> Unit) {
    CrashGlassSurface(content = content)
}

@Composable
private fun CrashGlassButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    style: AmberButtonStyle = AmberButtonStyle.Ghost,
    icon: String? = null,
    enabled: Boolean = true,
    height: androidx.compose.ui.unit.Dp = 44.dp
) {
    val shape = RoundedCornerShape(12.dp)
    val fill = when (style) {
        AmberButtonStyle.Primary -> Color(0x667EBFE3)
        AmberButtonStyle.Danger -> Color(0x665D829F)
        AmberButtonStyle.Ghost -> Color(0x24FFFFFF)
    }
    val actionModifier = modifier
        .height(height)
        .clip(shape)
        .background(fill, shape)
        .border(
            1.dp,
            Brush.linearGradient(
                listOf(
                    Color.White.copy(alpha = if (style == AmberButtonStyle.Primary) 0.62f else 0.34f),
                    Color(0xFF9BDFFF).copy(alpha = 0.20f),
                    Color.White.copy(alpha = 0.26f)
                )
            ),
            shape
        )
        .then(if (enabled) Modifier.amberTap(onClick) else Modifier)
        .padding(horizontal = 13.dp)
    Row(
        modifier = actionModifier,
        horizontalArrangement = Arrangement.Center,
        verticalAlignment = Alignment.CenterVertically
    ) {
        if (icon != null) {
            AmberIcon(icon, 17.dp, if (enabled) Color.White else Color.White.copy(alpha = 0.42f))
            Spacer(Modifier.width(7.dp))
        }
        Text(
            text = text,
            color = if (enabled) Color.White else Color.White.copy(alpha = 0.48f),
            fontSize = 13.sp,
            fontWeight = FontWeight.Bold,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis
        )
    }
}

"""
if "private fun CrashGlassSurface(" not in s:
    marker = "private fun sourceLabel(source: CrashSource): String = when (source) {"
    if marker not in s:
        raise SystemExit("Cannot insert the local Liquid Glass recovery components.")
    s = s.replace(marker, helpers + marker, 1)

for package in (
    "androidx.compose.animation.core.LinearEasing",
    "androidx.compose.animation.core.RepeatMode",
    "androidx.compose.animation.core.animateFloat",
    "androidx.compose.animation.core.infiniteRepeatable",
    "androidx.compose.animation.core.rememberInfiniteTransition",
    "androidx.compose.animation.core.tween",
    "androidx.compose.runtime.getValue",
    "androidx.compose.foundation.Canvas",
    "androidx.compose.foundation.Image",
    "androidx.compose.foundation.layout.ColumnScope",
    "androidx.compose.ui.draw.blur",
    "androidx.compose.ui.draw.drawBehind",
    "androidx.compose.ui.draw.shadow",
    "androidx.compose.ui.geometry.Offset",
    "androidx.compose.ui.graphics.Brush",
    "androidx.compose.ui.graphics.Color",
    "androidx.compose.ui.layout.ContentScale",
    "androidx.compose.ui.res.painterResource",
):
    s = add_import(s, package)

panel.write_text(s, encoding="utf-8")

for token in (
    "R.drawable.bounty_background_primary",
    "CrashGlassSurface(",
    "CrashGlassInfoBox(",
    "CrashGlassButton(",
    "bounty-recovery-card-sheen",
    "Pemulihan cepat",
    "CrashRecovery.apply(context, info, option)",
    "MCLogsUploader.uploadLog",
    "CrashUtils.shareLogFile(context, logFile)",
    "MCLogsUploader.uploadLogFile(logFile)",
):
    if token not in s:
        raise SystemExit("Recovery Liquid Glass validation failed: " + token)

print("BOUNTY CLIENT 1.2.0: crash/recovery page uses the user's wallpaper, frosted Liquid Glass panels and buttons, moving reflections and retained recovery/log/report actions.")
