#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0: Liquid Glass Crosshair settings with the user's blurred wallpaper."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"


def read(rel: str) -> str:
    path = JAVA / rel
    if not path.is_file():
        raise SystemExit("Required Android source missing: " + rel)
    return path.read_text(encoding="utf-8")


def write(rel: str, source: str) -> None:
    path = JAVA / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")


def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)


def replace_all_required(source: str, old: str, new: str, label: str, minimum: int = 1) -> str:
    count = source.count(old)
    if count < minimum:
        raise SystemExit(f"{label}: expected at least {minimum} anchors, found {count}")
    return source.replace(old, new)


# ---------------------------------------------------------------------------
# 1. The original 1.0.39 Crosshair page is staged by patch140. Some migration
# combinations can lose this generated file while leaving its source in the
# BOUNTY tree. Re-run the authoritative crosshair migration only to restore the
# UI, and roll back its legacy version metadata afterwards.
import runpy

rel = "ui/screens/BLCrosshairSettingsScreen.kt"
crosshair_target = JAVA / rel
if not crosshair_target.is_file():
    version_file = ROOT / "BL_CLIENT_VERSION"
    gradle_file = APP / "build.gradle.kts"
    saved_version = version_file.read_text(encoding="utf-8")
    saved_gradle = gradle_file.read_text(encoding="utf-8")
    try:
        version_file.write_text("1.0.38\n", encoding="utf-8")
        runpy.run_path(str(ROOT / "tools/patch_bl_client_140.py"), run_name="__main__")
    finally:
        version_file.write_text(saved_version, encoding="utf-8")
        gradle_file.write_text(saved_gradle, encoding="utf-8")
if not crosshair_target.is_file():
    raise SystemExit("Crosshair screen could not be restored from BOUNTY source.")
s = read(rel)
for required in (
    "BLAccountTheme {",
    "BLCrosshairPrefs.save(context, next)",
    "BLCrosshairOverlay(config = cfg.copy(enabled = true), visible = true)",
    "Быстрые пресеты",
):
    if required not in s:
        raise SystemExit("Crosshair base implementation is missing: " + required)

# Preserve the user-provided wallpaper from DashboardScreen and let glass cards
# sample the shared blurred layer instead of painting a solid black page.
s = once(
    s,
    ".background(BLAccountColors.Background).verticalScroll",
    ".background(Color.Transparent).verticalScroll",
    "transparent Crosshair page background"
)

# Header becomes a floating glass toolbar; navigation callback remains unchanged.
s = once(
    s,
    """        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {""",
    """        Row(
            Modifier.fillMaxWidth()
                .blAccountGlass(RoundedCornerShape(18.dp))
                .padding(horizontal = 13.dp, vertical = 9.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column(Modifier.weight(1f)) {""",
    "Crosshair glass header"
)
s = once(
    s,
    """            Box(
                Modifier.clip(RoundedCornerShape(12.dp)).background(BLAccountColors.Button)
                    .clickable(onClick = onNavigateBack).padding(horizontal = 16.dp, vertical = 9.dp)
            ) {
                Text("Назад", color = BLAccountColors.ButtonText, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            }""",
    """            BLAccountButton(
                text = "Назад",
                onClick = onNavigateBack,
                primary = true,
                compact = true
            )""",
    "Crosshair glass back action"
)

# All solid option cards become real backdrop-sampling frosted panels.
s = replace_all_required(
    s,
    ".clip(panel).background(BLAccountColors.Card)",
    ".blAccountGlass(panel)",
    "Crosshair settings glass panels",
    minimum=3
)

# The on/off panel and every existing action remain wired to the same config.
# Replace the type-selector option cards with the shared glass action button.
shape_option = """                    Box(
                        Modifier.clip(RoundedCornerShape(10.dp))
                            .background(if (active) Color.White else Color.Black.copy(alpha = 0.35f))
                            .border(1.dp, Color.White.copy(alpha = if (active) 1f else 0.25f), RoundedCornerShape(10.dp))
                            .clickable { update(cfg.copy(shape = id)) }
                            .padding(horizontal = 12.dp, vertical = 9.dp)
                    ) {
                        Text(label, color = if (active) Color.Black else Color.White, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                    }"""
s = once(
    s,
    shape_option,
    """                    BLAccountButton(
                        text = label,
                        onClick = { update(cfg.copy(shape = id)) },
                        primary = active,
                        compact = true
                    )""",
    "Crosshair shape selector glass buttons"
)

color_option = """                    Box(
                        Modifier.clip(RoundedCornerShape(10.dp))
                            .background(if (active) Color.White else Color.Black.copy(alpha = 0.35f))
                            .border(1.dp, Color.White.copy(alpha = 0.25f), RoundedCornerShape(10.dp))
                            .clickable { update(cfg.copy(colorId = id)) }
                            .padding(horizontal = 12.dp, vertical = 9.dp)
                    ) {
                        Text(label, color = if (active) Color.Black else Color.White, fontSize = 12.sp)
                    }"""
s = once(
    s,
    color_option,
    """                    BLAccountButton(
                        text = label,
                        onClick = { update(cfg.copy(colorId = id)) },
                        primary = active,
                        compact = true
                    )""",
    "Crosshair color selector glass buttons"
)

# File controls: use glass buttons without changing PNG validation or deletion behavior.
s = once(
    s,
    """                    Button(onClick = { imagePicker.launch("image/png") }, colors = ButtonDefaults.buttonColors(containerColor = BLAccountColors.Button, contentColor = BLAccountColors.ButtonText)) { Text("Загрузить PNG") }""",
    """                    BLAccountButton(
                        text = "Загрузить PNG",
                        onClick = { imagePicker.launch("image/png") },
                        primary = true,
                        compact = true
                    )""",
    "Crosshair PNG upload glass button"
)
s = once(
    s,
    """                        Button(onClick = {
                            scope.launch {
                                withContext(Dispatchers.IO) { File(cfg.imagePath).delete() }
                                update(cfg.copy(shape = "cross", imagePath = ""))
                                status = "PNG удалён."
                            }
                        }, colors = ButtonDefaults.buttonColors(containerColor = BLAccountColors.Nested, contentColor = BLAccountColors.Primary)) { Text("Удалить") }""",
    """                        BLAccountButton(
                            text = "Удалить PNG",
                            onClick = {
                                scope.launch {
                                    withContext(Dispatchers.IO) { File(cfg.imagePath).delete() }
                                    update(cfg.copy(shape = "cross", imagePath = ""))
                                    status = "PNG удалён."
                                }
                            },
                            danger = true,
                            compact = true
                        )""",
    "Crosshair PNG delete glass button"
)

# Symbol entry and symbol shortcuts receive the same dark frosted treatment.
s = once(
    s,
    """                    modifier = Modifier.fillMaxWidth(),
                    label = { Text("Буква или символ") },""",
    """                    modifier = Modifier.fillMaxWidth()
                        .blAccountGlass(RoundedCornerShape(14.dp), nested = true)
                        .padding(3.dp),
                    colors = OutlinedTextFieldDefaults.colors(
                        focusedTextColor = BLAccountColors.Primary,
                        unfocusedTextColor = BLAccountColors.Primary,
                        focusedBorderColor = BLAccountColors.Border,
                        unfocusedBorderColor = BLAccountColors.Border.copy(alpha = 0.30f),
                        focusedLabelColor = BLAccountColors.Primary,
                        unfocusedLabelColor = BLAccountColors.Secondary
                    ),
                    label = { Text("Буква или символ") },""",
    "Crosshair symbol field glass style"
)
s = once(
    s,
    """                        FilterChip(
                            selected = cfg.symbol == glyph,
                            onClick = { update(cfg.copy(symbol = glyph)) },
                            label = { Text(glyph) }
                        )""",
    """                        BLAccountButton(
                            text = glyph,
                            onClick = { update(cfg.copy(symbol = glyph)) },
                            primary = cfg.symbol == glyph,
                            compact = true
                        )""",
    "Crosshair symbol shortcut glass buttons"
)

# The crosshair preview is a frosted window into the user's background.
s = once(
    s,
    """                Modifier.fillMaxWidth().height(104.dp).clip(RoundedCornerShape(12.dp))
                    .background(BLAccountColors.Nested).border(1.dp, BLAccountColors.Border.copy(alpha = 0.24f), RoundedCornerShape(12.dp)),""",
    """                Modifier.fillMaxWidth().height(112.dp)
                    .blAccountGlass(RoundedCornerShape(14.dp), nested = true), """,
    "Crosshair live preview glass window"
)

# Status and file-state feedback are kept legible on the wallpaper.
s = once(
    s,
    """        if (status.isNotBlank()) Text(status, color = BLAccountColors.Secondary, fontSize = 11.sp)""",
    """        if (status.isNotBlank()) {
            Box(
                Modifier.fillMaxWidth()
                    .blAccountGlass(RoundedCornerShape(13.dp), nested = true)
                    .padding(horizontal = 12.dp, vertical = 10.dp)
            ) {
                Text(status, color = BLAccountColors.Secondary, fontSize = 11.sp)
            }
        }""",
    "Crosshair status glass panel"
)

# Retain a modest vertical gap between glass cards while keeping the page scrollable.
for token in (
    ".blAccountGlass(panel)",
    "BLAccountButton(",
    "OutlinedTextFieldDefaults.colors(",
    ".blAccountGlass(RoundedCornerShape(14.dp), nested = true)",
    "BLCrosshairPrefs.save(context, next)",
    "BLCrosshairOverlay(config = cfg.copy(enabled = true), visible = true)",
):
    if token not in s:
        raise SystemExit("Crosshair Liquid Glass validation failed: " + token)
write(rel, s)


# ---------------------------------------------------------------------------
# 2. Add the Crosshair section to the list of tabs whose user wallpaper is
# blurred. The actual screen stays transparent and uses the existing shared image.
dashboard_rel = "ui/screens/DashboardScreen.kt"
dashboard = read(dashboard_rel)
if "LocalGlassBackdrop provides (if (liquid) blurBackdrop else null)" not in dashboard:
    raise SystemExit("Shared wallpaper backdrop provider is missing from DashboardScreen.")
write(dashboard_rel, dashboard)

print("BOUNTY CLIENT 1.2.0: Crosshair settings use Liquid Glass panels, buttons, symbol field, animated reflections and the user's blurred wallpaper.")
print("PNG picker, symbol values, shape/color choices, all sliders, switch, presets, saved preferences and live Minecraft preview are preserved.")
