#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.8: extend the existing crosshair panel and render custom PNG/glyph overlays in Minecraft."""
from pathlib import Path
import re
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

# A. Replace the existing crosshair panel implementation while keeping its Dashboard route API.
for source, target in [
    (ROOT / "BL-CLIENT-ANDROID/BLCrosshairOverlay.kt", APP / JAVA / "ui/components/BLCrosshairOverlay.kt"),
    (ROOT / "BL-CLIENT-ANDROID/BLCrosshairSettingsScreen.kt", APP / JAVA / "ui/screens/BLCrosshairSettingsScreen.kt"),
]:
    if not source.is_file():
        raise SystemExit("Missing BOUNTY crosshair source: " + str(source.relative_to(ROOT)))
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

# B. Extend the existing SharedPreferences model; old settings remain compatible.
prefs_rel = JAVA + "/core/settings/BLCrosshairPrefs.kt"
prefs = read(prefs_rel)
old_model = '    val colorId: String = "white"\n)'
new_model = '    val colorId: String = "white",\n    val imagePath: String = "",\n    val symbol: String = "+"\n)'
if new_model not in prefs:
    if old_model not in prefs:
        raise SystemExit("Existing crosshair preferences model anchor missing.")
    prefs = prefs.replace(old_model, new_model, 1)
old_load = '            p.getString("color", "white") ?: "white"\n        )'
new_load = '            p.getString("color", "white") ?: "white",\n            p.getString("image_path", "") ?: "",\n            p.getString("symbol", "+") ?: "+"\n        )'
if new_load not in prefs:
    if old_load not in prefs:
        raise SystemExit("Existing crosshair preferences load anchor missing.")
    prefs = prefs.replace(old_load, new_load, 1)
old_save = '            .putString("color", c.colorId).apply()'
new_save = '            .putString("color", c.colorId)\n            .putString("image_path", c.imagePath)\n            .putString("symbol", c.symbol).apply()'
if new_save not in prefs:
    if old_save not in prefs:
        raise SystemExit("Existing crosshair preferences save anchor missing.")
    prefs = prefs.replace(old_save, new_save, 1)
prefs = prefs.replace('coerceIn(3f, 28f)', 'coerceIn(3f, 64f)')
write(prefs_rel, prefs)

# C. Replace the existing Canvas-only crosshair renderer with the shared overlay renderer.
game_rel = JAVA + "/GameActivity.kt"
game = read(game_rel)
overlay_import = "import com.israadev.nuxlauncher.ui.components.BLCrosshairOverlay"
if overlay_import not in game:
    anchor = "import com.israadev.nuxlauncher.core.settings.BLCrosshairPrefs\n"
    if anchor not in game:
        raise SystemExit("GameActivity existing crosshair preferences import missing.")
    game = game.replace(anchor, anchor + overlay_import + "\n", 1)

pattern = re.compile(
    r'        if \(crosshairConfig\.enabled && gameCursorMode == CURSOR_DISABLED\) \{\n'
    r'            Canvas\(Modifier\.fillMaxSize\(\)\) \{[\s\S]*?\n'
    r'        \}\n\n',
    re.MULTILINE
)
replacement = """        BLCrosshairOverlay(
            config = crosshairConfig,
            visible = gameCursorMode == CURSOR_DISABLED
        )

"""
game, count = pattern.subn(replacement, game, count=1)
if count == 0 and "BLCrosshairOverlay(" not in game:
    raise SystemExit("Existing in-game crosshair draw block was not found.")
write(game_rel, game)

# D. Ensure the existing sidebar route is preserved and the new UI retains its route callback.
dashboard = read(JAVA + "/ui/screens/DashboardScreen.kt")
if '"crosshair" -> BLCrosshairSettingsScreen(' not in dashboard:
    raise SystemExit("Existing dedicated Crosshair route is missing.")
screen_text = read(JAVA + "/ui/screens/BLCrosshairSettingsScreen.kt")
for required in ("onNavigateBack: () -> Unit", "BLCrosshairPrefs.load(context)", "imagePicker", "cfg.symbol"):
    if required not in screen_text:
        raise SystemExit("Crosshair panel integration is incomplete: " + required)
if "imagePath" not in prefs or "symbol" not in prefs:
    raise SystemExit("Custom image and symbol preferences are not persisted.")
if "BLCrosshairOverlay(" not in game:
    raise SystemExit("The crosshair overlay is not mounted in GameActivity.")
print("BL-Client 1.0.8: existing Crosshair section retained; PNG import, text/glyph mode and live in-game overlay integrated.")
