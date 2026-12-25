#!/usr/bin/env python3
"""BL-CLIENT 1.0.30 mobile touch migration and build-time input checks."""
from pathlib import Path
import re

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
if "fun getDefaultButtons()" not in controls or "withSystemButtons" not in controls:
    raise SystemExit("The underlying editable control-layout manager is missing.")
# patch_bl_client_113.py intentionally removed the old MENU pill. This patch restores
# one draggable system control below, so do not require the old MENU record here.
editor_rel = "ui/screens/CustomGuiEditorScreen.kt"
editor = read(editor_rel)
if "detectDragGestures(" not in editor or "ControlLayoutManager.saveButtons(context, buttonsList)" not in editor:
    raise SystemExit("The control editor cannot move/save the menu button.")


# Replace the independent floating BL button with one movable system control in the editor.
game_rel = "GameActivity.kt"
game = read(game_rel)
fixed_button_pattern = (
    r"(?ms)^        if \(controlsAllowed && !ghostControls && !showInGameSettingsDialog\) \{\s*"
    r"Box\(modifier = Modifier\.fillMaxSize\(\)\) \{\s*"
    r"BLClientMenuButton\(\s*"
    r"modifier = Modifier\.align\(Alignment\.TopEnd\)\.padding\(top = 12\.dp, end = 12\.dp\),\s*"
    r"onClick = \{ showInGameSettingsDialog = true \}\s*"
    r"\)\s*\}\s*\}\s*"
)
game, removed_fixed_button = re.subn(fixed_button_pattern, "", game, count=1)
if removed_fixed_button != 1 and "BLClientMenuButton(" in game:
    raise SystemExit("Found an unexpected fixed BL button block; refusing unsafe deletion.")
write(game_rel, game)

# Restore the built-in MENU pill: it is the control-editor item that carries the BL icon.
manager_rel = "core/controls/ControlLayoutManager.kt"
manager = read(manager_rel)
helper_old = """    private fun withoutMenuButton(list: List<CustomControlButton>): List<CustomControlButton> =
        list.filterNot { it.isSystem && (it.systemAction == "MENU" || it.systemAction == "CLOSE") }

"""
helper_new = """    // Keep exactly one editable BL menu control in every saved/imported layout.
    private fun withoutMenuButton(list: List<CustomControlButton>): List<CustomControlButton> {
        val existing = list.firstOrNull {
            it.isSystem && (it.systemAction == "MENU" || it.systemAction == "CLOSE")
        }
        val menu = existing?.copy(
            id = "sys_close",
            name = "MENU",
            widthDp = maxOf(existing.widthDp, 44),
            heightDp = maxOf(existing.heightDp, 32),
            isSystem = true,
            systemAction = "MENU"
        ) ?: CustomControlButton(
            id = "sys_close", name = "MENU",
            xPercent = 96f, yPercent = 9f, widthDp = 44, heightDp = 32,
            opacity = 0.9f, cornerRadiusDp = 16,
            isSystem = true, systemAction = "MENU"
        )
        return list.filterNot {
            it.isSystem && (it.systemAction == "MENU" || it.systemAction == "CLOSE")
        } + menu
    }

"""
if helper_old in manager:
    manager = replace_once(manager, helper_old, helper_new, "restore a single movable menu control")
elif "private fun withoutMenuButton(" not in manager:
    layout_file_block = """    private fun getLayoutFile(context: Context): File {
        val dir = File(context.filesDir, "controls")
        if (!dir.exists()) dir.mkdirs()
        return File(dir, "default_layout.json")
    }

"""
    if manager.count(layout_file_block) != 1:
        raise SystemExit("Could not locate ControlLayoutManager insertion point for the movable MENU control.")
    manager = manager.replace(layout_file_block, layout_file_block + helper_new, 1)


# New installs also start with the editable menu pill. Insert before the closing
# parenthesis of the getDefaultButtons() list; use the following method boundary rather
# than counting characters inside Kotlin comments and string literals.
default_start = manager.find("fun getDefaultButtons(): List<CustomControlButton>")
if default_start < 0:
    raise SystemExit("Could not locate the default touch-control list.")
list_open = manager.find("return listOf(", default_start)
if list_open < 0:
    raise SystemExit("Could not locate the default controls listOf.")
list_open += len("return listOf")
next_method = re.search(
    r"(?m)^    (?:private )?fun [A-Za-z0-9_]+\(",
    manager[list_open:]
)
if next_method is None:
    method_end = len(manager)
else:
    method_end = list_open + next_method.start()
list_close = manager.rfind(")", list_open, method_end)
if list_close < 0:
    raise SystemExit("Could not safely locate end of default controls.")
default_menu = """            CustomControlButton(
                id = "sys_close", name = "MENU",
                xPercent = 96f, yPercent = 9f, widthDp = 44, heightDp = 32,
                opacity = 0.9f, cornerRadiusDp = 16,
                isSystem = true, systemAction = "MENU"
            ),
"""
if 'id = "sys_close"' not in manager[list_open:list_close]:
    manager = manager[:list_close].rstrip() + "\n" + default_menu.rstrip() + "\n" + manager[list_close:]


write(manager_rel, manager)

# Undo the old 1.0.12 "fixed button only" renderer override and display the MENU system item.
overlay_rel = "ui/control/ControlOverlay.kt"
overlay = read(overlay_rel)
overlay = replace_once(
    overlay,
    "val hasPill = false",
    "val hasPill = buttons.any { it.isMenuPill() }",
    "let the editable menu pill own the menu and hide-GUI actions"
)
disabled_branch = '                    "MENU", "CLOSE" -> Unit'
active_branch = """                    "MENU", "CLOSE" -> PlacedAt(buttonsAsWindows, left, top) { place ->
                        MenuPillButton(
                            btn = btn,
                            modifier = place,
                            uiHidden = !controlsVisible,
                            onMenu = onOpenMenu,
                            onToggleUi = onToggleControls
                        )
                    }"""
overlay = replace_once(overlay, disabled_branch, active_branch, "restore the in-game editable menu pill")

for import_line in (
    "import androidx.compose.foundation.Image",
    "import androidx.compose.ui.layout.ContentScale",
    "import androidx.compose.ui.res.painterResource",
):
    if import_line not in overlay:
        overlay = overlay.replace("package com.israadev.nuxlauncher.ui.control\n", "package com.israadev.nuxlauncher.ui.control\n\n" + import_line + "\n", 1)
# Add the supplied client icon inside the existing draggable menu pill. Locate the
# end of that composable's Box call instead of matching its pointerInput implementation,
# which differs between launcher revisions.
pill_start = overlay.find("private fun MenuPillButton(")
if pill_start < 0:
    raise SystemExit("The movable MenuPillButton composable is missing.")
pill_end = overlay.find("\n}\n", pill_start)
if pill_end < 0:
    raise SystemExit("Could not locate the end of MenuPillButton.")
pill = overlay[pill_start:pill_end]
if "R.drawable.bl_client_icon" not in pill:
    box_matches = list(re.finditer(r"(?m)^([ \t]*)\)[ \t]*$", pill))
    if not box_matches:
        raise SystemExit("Could not locate the Box closing line in MenuPillButton.")
    # detectTapGestures also closes with ')'; the final matching line closes the Box.
    box_close = box_matches[-1]
    indent = box_close.group(1)
    child_indent = indent + "    "
    image_block = (
        indent + ") {\n" +
        child_indent + "Image(\n" +
        child_indent + "    painter = painterResource(com.israadev.nuxlauncher.R.drawable.bl_client_icon),\n" +
        child_indent + '    contentDescription = "BL-CLIENT",\n' +
        child_indent + "    contentScale = ContentScale.Fit,\n" +
        child_indent + "    modifier = Modifier.align(Alignment.CenterStart).padding(start = 4.dp).size(17.dp)\n" +
        child_indent + ")\n" +
        indent + "}"
    )
    pill = pill[:box_close.start()] + image_block + pill[box_close.end():]
    overlay = overlay[:pill_start] + pill + overlay[pill_end:]
write(overlay_rel, overlay)

# Match the editor preview to the actual in-game menu button so it can be positioned accurately.
editor_rel = "ui/screens/CustomGuiEditorScreen.kt"
editor = read(editor_rel)
for import_line in (
    "import androidx.compose.foundation.Image",
    "import androidx.compose.ui.layout.ContentScale",
    "import androidx.compose.ui.res.painterResource",
):
    if import_line not in editor:
        editor = editor.replace("package com.israadev.nuxlauncher.ui.screens\n", "package com.israadev.nuxlauncher.ui.screens\n\n" + import_line + "\n", 1)
editor_anchor = """                    }
            )"""
editor_replacement = """                    },
                    contentAlignment = Alignment.CenterStart
            ) {
                if (btn.isMenuPill()) {
                    Image(
                        painter = painterResource(com.israadev.nuxlauncher.R.drawable.bl_client_icon),
                        contentDescription = "BL-CLIENT",
                        contentScale = ContentScale.Fit,
                        modifier = Modifier.padding(start = 4.dp).size(17.dp)
                    )
                }
            }"""
if editor.count(editor_anchor) != 1:
    raise SystemExit("Could not safely add the BL icon to the draggable control-editor preview.")
editor = editor.replace(editor_anchor, editor_replacement, 1)
write(editor_rel, editor)

# Final checks for one editable menu item and no independent floating icon.
manager = read(manager_rel)
overlay = read(overlay_rel)
game = read(game_rel)
editor = read(editor_rel)
if 'systemAction = "MENU"' not in manager or '"MENU", "CLOSE" -> PlacedAt' not in overlay:
    raise SystemExit("The draggable MENU pill is not connected to the game overlay.")
if "BLClientMenuButton(" in game:
    raise SystemExit("The separate fixed BL menu button is still active.")
if "btn.isMenuPill()" not in editor or "R.drawable.bl_client_icon" not in editor:
    raise SystemExit("The control editor does not preview the movable BL menu icon.")

print("BL-CLIENT 1.0.30: direct touch, editable BL icon menu and no duplicate fixed menu button.")
