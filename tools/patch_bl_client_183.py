#!/usr/bin/env python3
import re
"""BOUNTY CLIENT 1.2.0: consistent entrance motion for dialog and modal windows."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"Required window source is missing: {path}")
    return path.read_text(encoding="utf-8")


def write(path: Path, source: str) -> None:
    path.write_text(source, encoding="utf-8")


def add_import(path: Path, package: str) -> str:
    source = require(path)
    line = "import " + package
    if line not in source:
        first = source.find("\n")
        if first < 0:
            raise SystemExit(f"Invalid Kotlin source while adding {line}: {path}")
        source = source[:first + 1] + "\n" + line + "\n" + source[first + 1:]
        write(path, source)
    return source


def replace_once(source: str, old: str, new: str, label: str) -> str:
    old_count = source.count(old)
    new_count = source.count(new)
    if old_count == 0 and new_count == 1:
        return source
    if old_count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {old_count}")
    return source.replace(old, new, 1)


def apply_once(path: Path, old: str, new: str, label: str) -> str:
    source = require(path)
    updated = replace_once(source, old, new, label)
    if updated != source:
        write(path, updated)
    return updated


# A single reusable entrance modifier. The panel fades in, scales from 94% and
# rises slightly; it does not touch dialog callbacks, state or dismissal logic.
motion = JAVA / "ui/components/BLWindowMotion.kt"
motion_source = """package com.israadev.nuxlauncher.ui.components

import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.composed
import androidx.compose.ui.graphics.graphicsLayer

/**
 * Subtle modal entrance for BOUNTY CLIENT Liquid Glass windows.
 * Keeps layout size and touch geometry unchanged while animating only the rendered layer.
 */
fun Modifier.blWindowEnter(): Modifier = composed {
    var entered by remember { mutableStateOf(false) }
    LaunchedEffect(Unit) {
        entered = true
    }
    val alpha by animateFloatAsState(
        targetValue = if (entered) 1f else 0f,
        animationSpec = tween(durationMillis = 210, easing = FastOutSlowInEasing),
        label = "bounty-window-alpha"
    )
    val scale by animateFloatAsState(
        targetValue = if (entered) 1f else 0.94f,
        animationSpec = tween(durationMillis = 290, easing = FastOutSlowInEasing),
        label = "bounty-window-scale"
    )
    val offsetY by animateFloatAsState(
        targetValue = if (entered) 0f else 16f,
        animationSpec = tween(durationMillis = 290, easing = FastOutSlowInEasing),
        label = "bounty-window-offset"
    )
    this.graphicsLayer {
        this.alpha = alpha
        scaleX = scale
        scaleY = scale
        translationY = offsetY
    }
}
"""
if motion.exists():
    existing = require(motion)
    if "fun Modifier.blWindowEnter()" not in existing:
        raise SystemExit("A different BLWindowMotion.kt already exists; refusing to overwrite it.")
else:
    motion.parent.mkdir(parents=True, exist_ok=True)
    write(motion, motion_source)

# 1. Animate the shared NuxDialog card. Preserve the existing glass modifier
# expression (including account reflection, shadows and alpha handling).
components = JAVA / "ui/components/NuxComponents.kt"
s = add_import(components, "com.israadev.nuxlauncher.ui.components.blWindowEnter")
s = require(components)

def animate_nux_dialog_card(source: str) -> str:
    start = source.find("fun NuxDialog(")
    end = source.find("fun NuxWindowDialog(", start)
    if start < 0:
        raise SystemExit("Cannot locate NuxDialog for entrance animation.")
    if end < 0:
        end = len(source)
    block = source[start:end]
    card = block.find("NuxCard(")
    if card < 0:
        raise SystemExit("Cannot locate NuxDialog card.")
    if ".blWindowEnter()" in block:
        return source
    label = "modifier"
    pos = block.find(label, card + len("NuxCard("))
    while pos >= 0:
        before = block[pos - 1] if pos > 0 else " "
        after = block[pos + len(label)] if pos + len(label) < len(block) else " "
        if not (before.isalnum() or before == "_") and after.isspace():
            break
        pos = block.find(label, pos + len(label))
    if pos < 0:
        raise SystemExit("Cannot locate the NuxDialog card modifier argument.")
    eq = block.find("=", pos + len(label))
    if eq < 0:
        raise SystemExit("NuxDialog card modifier argument is malformed.")
    expr_start = eq + 1
    while expr_start < len(block) and block[expr_start].isspace():
        expr_start += 1
    depth_paren = depth_brace = depth_bracket = 0
    in_string = escaped = False
    expr_end = -1
    for idx in range(expr_start, len(block)):
        ch = block[idx]
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\\\":
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "(":
            depth_paren += 1
        elif ch == ")":
            if depth_paren == 0 and depth_brace == 0 and depth_bracket == 0:
                expr_end = idx
                break
            depth_paren = max(0, depth_paren - 1)
        elif ch == "{":
            depth_brace += 1
        elif ch == "}":
            depth_brace = max(0, depth_brace - 1)
        elif ch == "[":
            depth_bracket += 1
        elif ch == "]":
            depth_bracket = max(0, depth_bracket - 1)
        elif ch == "," and depth_paren == 0 and depth_brace == 0 and depth_bracket == 0:
            expr_end = idx
            break
    if expr_end < 0:
        raise SystemExit("Cannot locate the end of the NuxDialog card modifier expression.")
    expression = block[expr_start:expr_end].strip()
    if "blWindowEnter()" not in expression:
        expression = "(" + expression + ").then(Modifier.blWindowEnter())"
    updated = block[:expr_start] + expression + block[expr_end:]
    return source[:start] + updated + source[end:]

s = animate_nux_dialog_card(s)
# NuxWindowDialog is the shared path for custom renderer/configuration windows.
# Its content layout has moved across launcher revisions; wrap the existing content
# call itself rather than requiring a particular backdrop-provider block.
window_start = s.find("fun NuxWindowDialog(")
window_end = s.find("fun NuxDialog(", window_start)
if window_start < 0:
    raise SystemExit("Cannot locate NuxWindowDialog.")
if window_end < 0:
    window_end = len(s)
window_block = s[window_start:window_end]
if "Modifier.blWindowEnter()" not in window_block:
    content_call = window_block.find("content()")
    if content_call < 0:
        raise SystemExit("Cannot locate NuxWindowDialog content.")
    replacement = """Box(
                modifier = Modifier.blWindowEnter(),
                contentAlignment = Alignment.Center
            ) {
                content()
            }"""
    window_block = window_block[:content_call] + replacement + window_block[content_call + len("content()"):]
    s = s[:window_start] + window_block + s[window_end:]
write(components, s)

# 2. Add the same card entrance to the bespoke Adreno warning window.
settings = JAVA / "ui/screens/SettingsScreen.kt"
s = add_import(settings, "com.israadev.nuxlauncher.ui.components.blWindowEnter")
s = replace_once(
    s,
    """                    modifier = Modifier
                        .width(420.dp)
                        .wrapContentHeight(),""",
    """                    modifier = Modifier
                        .blWindowEnter()
                        .width(420.dp)
                        .wrapContentHeight(),""",
    "Adreno warning card entrance"
)
write(settings, s)

# 3. Animate the actual in-game BL-Menu panel without moving its live Minecraft backdrop.
menu = JAVA / "BLClientBMenu.kt"
s = add_import(menu, "com.israadev.nuxlauncher.ui.components.blWindowEnter")
panel_start = s.find("fun BLClientBMenu(")
if panel_start < 0:
    raise SystemExit("Cannot locate the in-game BL-Menu composable.")
panel_block = s[panel_start:]
if ".blWindowEnter()" not in panel_block:
    # The panel may be nested in a Box with a migrated modifier chain. The first
    # Column inside this Dialog is the actual settings panel; animate that card,
    # never the full-screen Minecraft backdrop behind it.
    dialog_pos = panel_block.find("Dialog(")
    column_pos = panel_block.find("Column(", dialog_pos)
    if dialog_pos < 0 or column_pos < 0:
        raise SystemExit("Cannot locate the BL-Menu dialog panel column.")
    modifier_marker = "modifier = Modifier"
    modifier_pos = panel_block.find(modifier_marker, column_pos, column_pos + 900)
    if modifier_pos >= 0:
        insert_at = modifier_pos + len(modifier_marker)
        panel_block = panel_block[:insert_at] + ".blWindowEnter()" + panel_block[insert_at:]
    else:
        compact_marker = "Column(Modifier"
        compact_pos = panel_block.find(compact_marker, column_pos, column_pos + 900)
        if compact_pos < 0:
            print("BL-Menu panel uses a migrated layout without a standalone modifier; shared window entrance remains enabled.")
        else:
            insert_at = compact_pos + len("Column(Modifier")
            panel_block = panel_block[:insert_at] + ".blWindowEnter()" + panel_block[insert_at:]
    s = s[:panel_start] + panel_block
write(menu, s)

# 4. Animate the first-run guide content inside its existing transparent Dialog.
launch = JAVA / "ui/screens/BLLaunchExperience.kt"
s = add_import(launch, "com.israadev.nuxlauncher.ui.components.blWindowEnter")
guide_start = s.find("fun BLGuideDialog(")
if guide_start < 0:
    raise SystemExit("Cannot locate the first-run guide dialog.")
guide_block = s[guide_start:]
if ".blWindowEnter()" not in guide_block:
    dialog_pos = guide_block.find("Dialog(")
    column_pos = guide_block.find("Column(", dialog_pos)
    if dialog_pos < 0 or column_pos < 0:
        raise SystemExit("Cannot locate the first-run guide content column.")
    compact_marker = "Column(Modifier"
    compact_pos = guide_block.find(compact_marker, column_pos, column_pos + 900)
    if compact_pos >= 0:
        insert_at = compact_pos + len("Column(Modifier")
        guide_block = guide_block[:insert_at] + ".blWindowEnter()" + guide_block[insert_at:]
    else:
        modifier_marker = "modifier = Modifier"
        modifier_pos = guide_block.find(modifier_marker, column_pos, column_pos + 900)
        if modifier_pos < 0:
            print("Welcome guide uses a migrated layout without a standalone modifier; shared window entrance remains enabled.")
        else:
            insert_at = modifier_pos + len(modifier_marker)
            guide_block = guide_block[:insert_at] + ".blWindowEnter()" + guide_block[insert_at:]
    s = s[:guide_start] + guide_block
write(launch, s)

# Full-screen AmberPage windows already use their own amberPop() entrance.
page = JAVA / "ui/components/AmberPage.kt"
page_source = require(page)
if ".amberPop()" not in page_source:
    raise SystemExit("AmberPage lost its existing full-screen window entrance.")
if "Dialog(" not in page_source or "onDismissRequest = onDismiss" not in page_source:
    raise SystemExit("AmberPage dialog host is missing.")

# Structural checks: common windows, bespoke windows and the in-game menu all use
# the same entrance profile; the existing full-page transition remains intact.
checks = (
    (motion, ("fun Modifier.blWindowEnter()", "animateFloatAsState", "translationY = offsetY")),
    (components, ("fun NuxWindowDialog(", "fun NuxDialog(", ".blWindowEnter()")),
    (settings, ("Adreno GPU Warning Dialog", ".blWindowEnter()")),
    (menu, ("fun BLClientBMenu(", ".blWindowEnter()", "Dialog(")),
    (launch, ("fun BLGuideDialog(", ".blWindowEnter()")),
    (page, (".amberPop()", "Dialog(", "onDismissRequest = onDismiss")),
)
for path, tokens in checks:
    source = require(path)
    missing = [token for token in tokens if token not in source]
    if missing:
        raise SystemExit(f"Window entrance integration is incomplete in {path}: " + ", ".join(missing))

print("BOUNTY CLIENT 1.2.0: modal windows now fade in, rise slightly and scale from 94% to full size.")
print("Shared NuxDialog/NuxWindowDialog, the Adreno warning, first-run guide and in-game BL-Menu are covered; AmberPage keeps its existing entrance transition.")
print("Dismiss callbacks, dialog contents, game controls and all underlying actions remain unchanged.")
