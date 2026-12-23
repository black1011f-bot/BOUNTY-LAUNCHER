#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.8: native in-game crosshair, PNG import and glyph crosshair."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("1.0.8 required source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, value: str) -> None:
    path = APP / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")

# A. Install native Compose components authored in this repository.
for source, target in [
    (ROOT / "BL-CLIENT-ANDROID/BLCrosshairOverlay.kt", APP / JAVA / "ui/components/BLCrosshairOverlay.kt"),
    (ROOT / "BL-CLIENT-ANDROID/BLCrosshairSettingsScreen.kt", APP / JAVA / "ui/screens/BLCrosshairSettingsScreen.kt"),
]:
    if not source.is_file():
        raise SystemExit("Missing BOUNTY source: " + str(source.relative_to(ROOT)))
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

# B. Persist crosshair settings in the existing Gson-backed settings JSON.
model_rel = JAVA + "/core/models/LauncherSettings.kt"
model = read(model_rel)
anchor = "    // Ubahan tombol controller (mode terjemahan ke keyboard/mouse)"
fields = """    // Crosshair overlay rendered above the Minecraft surface while the world has captured the cursor.
    val crosshairEnabled: Boolean = false,
    val crosshairMode: String = "default", // default, image, symbol
    val crosshairImagePath: String = "",
    val crosshairSymbol: String = "+",
    val crosshairSizeDp: Int = 24, // 8 - 96
    val crosshairOpacityPercent: Int = 100, // 10 - 100
    val crosshairColorArgb: Int = 0xFFFFFFFF.toInt(),

"""
if fields.strip() not in model:
    if anchor not in model:
        raise SystemExit("LauncherSettings insertion anchor missing.")
    model = model.replace(anchor, fields + anchor, 1)
write(model_rel, model)

# C. Add a dedicated Crosshair category and settings page.
settings_rel = JAVA + "/ui/screens/SettingsScreen.kt"
settings = read(settings_rel)
category_anchor = '        Triple(1, "Управление", Icons.Outlined.SportsEsports),'
category_new = category_anchor + '\n        Triple(6, "Прицел", Icons.Outlined.GpsFixed),'
if 'Triple(6, "Прицел", Icons.Outlined.GpsFixed)' not in settings:
    if category_anchor not in settings:
        raise SystemExit("Settings categories anchor missing.")
    settings = settings.replace(category_anchor, category_new, 1)
page_anchor = '                        SettingsPage("Tentang", searching || section == 3) {'
page = """                        SettingsPage("Прицел", searching || section == 6) {
                            BLCrosshairSettingsScreen()
                        }

"""
if 'SettingsPage("Прицел", searching || section == 6)' not in settings:
    if page_anchor not in settings:
        raise SystemExit("Settings page insertion anchor missing.")
    settings = settings.replace(page_anchor, page + page_anchor, 1)
write(settings_rel, settings)

# D. Render the overlay above the live Minecraft surface. No pointer handlers are installed.
game_rel = "GameActivity.kt"
game = read(game_rel)
import_anchor = "import com.israadev.nuxlauncher.ui.components.GameLoadingOverlay"
if "import com.israadev.nuxlauncher.ui.components.BLCrosshairOverlay" not in game:
    if import_anchor not in game:
        raise SystemExit("GameActivity import anchor missing.")
    game = game.replace(import_anchor,
        import_anchor + "\nimport com.israadev.nuxlauncher.ui.components.BLCrosshairOverlay", 1)
overlay_anchor = "        // 2b. Game Loading Screen Overlay with Launcher Tips"
overlay_call = """        // BOUNTY crosshair: drawn directly over the live Minecraft surface, only in-world.
        // This Compose layer has no pointer input and does not consume gameplay touches.
        BLCrosshairOverlay(
            settings = launcherSettings,
            visible = controlsAllowed &&
                gameCursorMode == CURSOR_DISABLED &&
                !showInGameSettingsDialog &&
                !isCustomGuiEditorActive &&
                !streamerEditorOpen
        )

"""
if "BOUNTY crosshair: drawn directly over the live Minecraft surface" not in game:
    if overlay_anchor not in game:
        raise SystemExit("GameActivity crosshair insertion anchor missing.")
    game = game.replace(overlay_anchor, overlay_call + overlay_anchor, 1)
write(game_rel, game)

# E. Validate integration before Gradle starts.
if 'Triple(5, "Прицел", Icons.Outlined.GpsFixed)' not in settings:
    raise SystemExit("Crosshair category was not added.")
if 'SettingsPage("Прицел", searching || section == 5)' not in settings:
    raise SystemExit("Crosshair settings page was not added.")
if "BLCrosshairOverlay(" not in game:
    raise SystemExit("Crosshair is not wired into GameActivity.")
if "crosshairImagePath" not in model or "crosshairSymbol" not in model:
    raise SystemExit("Crosshair settings were not persisted.")
print("BL-Client 1.0.8: crosshair category, PNG import, text/glyph mode, size/opacity controls, and touch-through in-game overlay integrated.")
