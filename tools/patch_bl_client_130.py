#!/usr/bin/env python3
"""BL-CLIENT 1.0.30 mobile touch migration and build-time input checks."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app/src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("Required BL-CLIENT input source is missing: " + str(path))
    return path.read_text(encoding="utf-8")

def write(rel: str, data: str) -> None:
    path = APP / rel
    path.write_text(data, encoding="utf-8")

def replace_once(src: str, old: str, new: str, label: str) -> str:
    count = src.count(old)
    if count == 0 and new in src:
        return src
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one source anchor, found {count}")
    return src.replace(old, new, 1)

# New installs should operate as direct touch, not as a trackpad with a virtual mouse.
# Existing installs receive this once via PERF_REV, then their future preference is respected.
model_rel = "core/models/LauncherSettings.kt"
model = read(model_rel)
model = replace_once(
    model,
    'val mouseControlMode: String = "SLIDE", // "SLIDE" (Trackpad) or "CLICK" (Direct Touch)',
    'val mouseControlMode: String = "CLICK", // "CLICK" = direct touch by default; "SLIDE" = optional trackpad',
    "make direct touch the mobile default"
)
write(model_rel, model)

settings_rel = "core/settings/SettingsManager.kt"
settings = read(settings_rel)
settings = replace_once(
    settings,
    "private const val PERF_REV = 1",
    "private const val PERF_REV = 2",
    "advance one-time settings migration"
)
settings = replace_once(
    settings,
    "return s.copy(homeBgAnimate = false, homeAmbientEnabled = false, perfRev = PERF_REV)",
    "return s.copy(\n            homeBgAnimate = false,\n            homeAmbientEnabled = false,\n            mouseControlMode = \"CLICK\",\n            perfRev = PERF_REV\n        )",
    "migrate existing phones from virtual-mouse touchpad to direct touch"
)
write(settings_rel, settings)

# The input layer already maps CLICK to the finger position and sends the click there.
# Verify the exact implementation is present instead of masking the mouse cursor only.
touch_rel = "ui/control/SwitchableMouseLayout.kt"
touch = read(touch_rel)
required_touch = (
    "enum class MouseControlMode",
    "CLICK  // Direct touch",
    "currentControlMode == MouseControlMode.CLICK",
    "currentOnTap(clickPos)"
)
for marker in required_touch:
    if marker not in touch:
        raise SystemExit("Direct touch implementation check failed: " + marker)

# The movable MENU system button belongs to the existing control editor layout.
controls_rel = "core/controls/ControlLayoutManager.kt"
controls = read(controls_rel)
if 'id = "sys_close"' not in controls or 'systemAction = "MENU"' not in controls:
    raise SystemExit("The editable in-game MENU control is missing.")
editor_rel = "ui/screens/CustomGuiEditorScreen.kt"
editor = read(editor_rel)
if "detectDragGestures(" not in editor or "ControlLayoutManager.save(context, buttonsList)" not in editor:
    raise SystemExit("The control editor cannot move/save the menu button.")

print("BL-CLIENT 1.0.30: direct-touch default and one-time migration verified; movable MENU control remains connected.")
