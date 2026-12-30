#!/usr/bin/env python3
"""BOUNTY Launcher 1.2.01: Home-matched Liquid Glass for the control editor and routing fixes."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
UI = JAVA / "ui/screens"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"Required source is missing: {path}")
    return path.read_text(encoding="utf-8")


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)


def add_import(source: str, package: str) -> str:
    line = "import " + package
    if line in source:
        return source
    package_end = source.find("\n")
    if package_end < 0:
        raise SystemExit("Cannot add import to malformed Kotlin source.")
    return source[:package_end + 1] + "\n" + line + source[package_end + 1:]


def matching_brace(source: str, opening: int) -> int:
    """Find a Kotlin block's closing brace while ignoring comments and string literals."""
    if opening < 0 or opening >= len(source) or source[opening] != "{":
        raise SystemExit("Expected a Kotlin opening brace.")
    depth = 0
    state = "code"
    escaped = False
    block_depth = 0
    i = opening
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if state == "line_comment":
            if ch == "\n":
                state = "code"
        elif state == "block_comment":
            if ch == "/" and nxt == "*":
                block_depth += 1
                i += 1
            elif ch == "*" and nxt == "/":
                block_depth -= 1
                i += 1
                if block_depth == 0:
                    state = "code"
        elif state == "string":
            if source.startswith('"""', i) and not escaped:
                state = "code"
                i += 2
            elif escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"' and not source.startswith('"""', i):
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
                block_depth = 1
                i += 1
            elif source.startswith('"""', i):
                state = "string"
                i += 2
            elif ch == '"':
                state = "string"
            elif ch == "'":
                state = "char"
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return i
        i += 1
    raise SystemExit("Could not match a Kotlin block; refusing to rewrite DashboardScreen.")


def unwrap_gui_editor_fast_path(source: str) -> str:
    """Move gui_editor into the common Dashboard composition with wallpaper and glass backdrop."""
    pattern = re.compile(
        r'(?m)^[ \t]*if[ \t]*\([ \t]*currentTab[ \t]*==[ \t]*"gui_editor"[ \t]*\)[ \t]*\{'
    )
    matches = list(pattern.finditer(source))
    if not matches:
        if re.search(r'(?m)^[ \t]*"gui_editor"[ \t]*->[ \t]*CustomGuiEditorScreen\(', source):
            return source
        raise SystemExit("DashboardScreen is missing the gui_editor fast path.")
    if len(matches) != 1:
        raise SystemExit(f"Expected one gui_editor fast path, found {len(matches)}.")

    start = matches[0].start()
    if_open = source.find("{", matches[0].start(), matches[0].end())
    if_close = matching_brace(source, if_open)
    after_if = if_close + 1
    while after_if < len(source) and source[after_if].isspace():
        after_if += 1
    else_match = re.match(r"else[ \t]*\{", source[after_if:])
    if else_match is None:
        raise SystemExit("gui_editor fast path is not followed by its expected else block.")
    else_open = after_if + else_match.end() - 1
    else_close = matching_brace(source, else_open)
    return source[:start] + source[else_open + 1:else_close] + source[else_close + 1:]


def restyle_editor(source: str) -> str:
    # Main editor canvas stays transparent so the Dashboard's secondary user wallpaper is visible.
    # Rewrite only the root BoxWithConstraints canvas background; leave card/button surfaces untouched.
    desired_canvas = "if (isIngame) Color.Black.copy(alpha = 0.18f) else Color.Transparent"

    def matching_parenthesis_end(text: str, opening: int) -> int:
        depth = 0
        state = "code"
        escaped = False
        i = opening
        while i < len(text):
            ch = text[i]
            if state == "string":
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
                if ch == '"':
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
        raise SystemExit("Could not match the root editor canvas background call.")

    root_box = source.find("BoxWithConstraints(")
    modifier_start = source.find("modifier = modifier", root_box)
    fill_start = source.find(".fillMaxSize()", modifier_start)
    if root_box < 0 or modifier_start < 0 or fill_start < 0:
        raise SystemExit("Cannot locate the root Control Editor canvas modifier.")
    background_start = source.find(".background(", fill_start)
    if background_start >= 0:
        opening = source.find("(", background_start)
        call_end = matching_parenthesis_end(source, opening)
        current_canvas = source[opening + 1:call_end - 1].strip()
        if current_canvas != desired_canvas:
            source = source[:opening + 1] + desired_canvas + source[call_end - 1:]
            print("Management editor root canvas background normalized to transparent Liquid Glass.")
        else:
            print("Management editor root canvas is already using the transparent Liquid Glass background.")
    else:
        insert_at = fill_start + len(".fillMaxSize()")
        source = source[:insert_at] + f".background({desired_canvas})" + source[insert_at:]
        print("Management editor root canvas received the transparent Liquid Glass background.")

    # Keep the editor grid visible against both supplied backgrounds without the old yellow cast.
    source = source.replace(
        "val dotColor = if (isIngame) Color.White.copy(alpha = 0.20f) else Color(0xFF242424)",
        "val dotColor = Color.White.copy(alpha = if (showGrid) 0.10f else 0.16f)"
    )
    source = source.replace(
        "var guideLineColor = if (isIngame) Color.White.copy(alpha = 0.15f) else Color(0xFF242424).copy(alpha = 0.6f)",
        "var guideLineColor = Color.White.copy(alpha = 0.20f)"
    )
    source = source.replace(
        "val lineColor = Color.White.copy(alpha = if (isIngame) 0.12f else 0.08f)",
        "val lineColor = Color.White.copy(alpha = 0.10f)"
    )
    source = source.replace(
        "guideLineColor = Color(0xFFFFD60A).copy(alpha = 0.35f)",
        "guideLineColor = Color.White.copy(alpha = 0.32f)"
    )

    # Actual bug fix: a transient zero-sized layout must never produce NaN/Infinity coordinates.
    source = replace_once(
        source,
        """onDrag = { change, dragAmount ->
                                change.consume()
                                val currentBtn = buttonsList.firstOrNull { it.id == btn.id } ?: return@detectDragGestures""",
        """onDrag = { change, dragAmount ->
                                if (!screenWidthPx.isFinite() || !screenHeightPx.isFinite() ||
                                    screenWidthPx <= 0f || screenHeightPx <= 0f
                                ) return@detectDragGestures
                                change.consume()
                                val currentBtn = buttonsList.firstOrNull { it.id == btn.id } ?: return@detectDragGestures""",
        "guard zero-sized screen before updating dragged control coordinates"
    )
    source = replace_once(
        source,
        "val newXPercent = (newCenterX / screenWidthPx) * 100f",
        "val newXPercent = ((newCenterX / screenWidthPx) * 100f).coerceIn(0f, 100f)",
        "clamp horizontal editor coordinates"
    )
    source = replace_once(
        source,
        "val newYPercent = (newCenterY / screenHeightPx) * 100f",
        "val newYPercent = ((newCenterY / screenHeightPx) * 100f).coerceIn(0f, 100f)",
        "clamp vertical editor coordinates"
    )

    # Back / Done button: change only its surface modifier. Keep its click/save action intact.
    back_label = 'contentDescription = if (isIngame) "Selesai" else "Kembali"'
    back_glass = ".blHomeGlass(RoundedCornerShape(10.dp), selected = isIngame)"
    old_back_surface = """.background(if (isIngame) Color(0xFFFFD60A) else Color(0xFF171717), RoundedCornerShape(8.dp))
                    .border(1.2.dp, if (isIngame) Color(0xFFE9E4CC) else Color(0xFF2E2E2E), RoundedCornerShape(8.dp))"""
    if back_glass not in source:
        if old_back_surface in source:
            source = replace_once(
                source,
                old_back_surface,
                back_glass,
                "replace opaque editor Back/Done button with Home glass"
            )
        else:
            label_at = source.find(back_label)
            if label_at < 0:
                raise SystemExit("Cannot locate the Control Editor Back/Done button content description.")
            box_start = source.rfind("Box(", 0, label_at)
            modifier_start = source.find("modifier = Modifier", box_start, label_at)
            click_at = source.find(".clickable {", modifier_start, label_at)
            if box_start < 0 or modifier_start < 0 or click_at < 0:
                raise SystemExit("Cannot isolate the Back/Done button modifier without touching its action.")
            background_start = source.find(".background(", modifier_start, click_at)
            if background_start >= 0:
                opening = source.find("(", background_start)
                end = matching_parenthesis_end(source, opening)
                source = source[:background_start] + back_glass + source[end:]
            else:
                modifier_text = source[modifier_start:click_at]
                if back_glass not in modifier_text:
                    raise SystemExit("Back/Done button has no identifiable background or Home glass surface.")
            # Remove the old extra border only from this button modifier; blHomeGlass draws its own border.
            click_at = source.find(".clickable {", modifier_start, label_at)
            border_start = source.find(".border(", modifier_start, click_at)
            if border_start >= 0:
                opening = source.find("(", border_start)
                end = matching_parenthesis_end(source, opening)
                source = source[:border_start] + source[end:]
    if back_glass not in source:
        raise SystemExit("Back/Done button Home glass surface verification failed.")
    source = source.replace(
        "tint = if (isIngame) Color(0xFF111111) else Color.White,",
        "tint = Color.White,"
    )
    source = source.replace(
        "color = if (isIngame) Color(0xFF111111) else Color.White,",
        "color = Color.White,"
    )

    # Bottom view selector rail. Rebuild only this Row's surface chain so prior theme
    # migrations (dark, blue glass, or already-white glass) cannot hide the anchor.
    marker = "// 3b. Pilih tampilan:"
    section = source.find(marker)
    if section < 0:
        raise SystemExit("Cannot locate the editor view selector.")
    rail_row = source.find("Row(", section)
    modifier_start = source.find("modifier = Modifier", rail_row)
    bottom_padding_anchor = ".padding(bottom = 6.dp)"
    bottom_padding = source.find(bottom_padding_anchor, modifier_start)
    rail_end_anchor = ".padding(horizontal = 6.dp, vertical = 4.dp),"
    rail_end = source.find(rail_end_anchor, bottom_padding if bottom_padding >= 0 else modifier_start)
    if rail_row < 0 or modifier_start < 0 or bottom_padding < 0 or rail_end < 0:
        raise SystemExit("Cannot isolate the editor view-selector Row modifier.")
    selector_chain = source[modifier_start:rail_end]
    required_rail_glass = ".blHomeGlass(RoundedCornerShape(12.dp))"
    if required_rail_glass not in selector_chain:
        surface_tokens = (".shadow(", ".clip(", ".background(", ".drawBehind", ".border(")
        surface_positions = [
            selector_chain.find(token, selector_chain.find(bottom_padding_anchor) + len(bottom_padding_anchor))
            for token in surface_tokens
        ]
        surface_positions = [position for position in surface_positions if position >= 0]
        if surface_positions:
            surface_start = modifier_start + min(surface_positions)
            source = (
                source[:surface_start]
                + required_rail_glass + "\n                    "
                + source[rail_end:]
            )
        else:
            source = (
                source[:rail_end]
                + required_rail_glass + "\n                    "
                + source[rail_end:]
            )
    selector_chain = source[modifier_start:source.find(rail_end_anchor, modifier_start)]
    if required_rail_glass not in selector_chain:
        raise SystemExit("Home glass surface was not applied to the editor view-selector rail.")

    # Selected/unselected view chip: normalize the visual modifier chain without changing its click action.
    chip_section = source.find("val chosen = viewMode == viewKey")
    if chip_section < 0:
        raise SystemExit("Cannot locate the editor view selector chips.")
    click_start = source.find(".clickable", chip_section)
    if click_start < 0 or click_start - chip_section > 2200:
        raise SystemExit("Cannot locate the view-selector chip click action.")
    chip_before_click = source[chip_section:click_start]
    chip_glass = ".blHomeGlass(RoundedCornerShape(8.dp), selected = chosen)"
    if chip_glass not in chip_before_click:
        surface_tokens = (".clip(", ".shadow(", ".background(", ".drawBehind", ".border(")
        surface_positions = [
            source.find(token, chip_section, click_start)
            for token in surface_tokens
        ]
        surface_positions = [position for position in surface_positions if position >= 0]
        if surface_positions:
            surface_start = min(surface_positions)
            source = (
                source[:surface_start]
                + chip_glass + "\n                            "
                + source[click_start:]
            )
        else:
            source = (
                source[:click_start]
                + chip_glass + "\n                            "
                + source[click_start:]
            )
    # Verify the selector keeps its original click handler and now has the Home glass surface.
    chip_section = source.find("val chosen = viewMode == viewKey")
    click_start = source.find(".clickable", chip_section)
    if chip_glass not in source[chip_section:click_start] or click_start < 0:
        raise SystemExit("Home glass surface was not applied to the view-selector chip.")
    source = source.replace(
        "color = if (chosen) Color(0xFF10202D) else Color(0xFFEAF5FC),",
        "color = Color.White,"
    )
    source = source.replace(
        "color = if (chosen) Color(0xFF111111) else Color.White,",
        "color = Color.White,"
    )

    # Preview return pill and in-game status badge. Find each by its stable visible
    # label and replace only the surface modifiers before its click/content section.
    def normalize_labeled_surface(marker: str, container: str, click_marker: str | None, label: str) -> None:
        nonlocal source
        marker_at = source.find(marker)
        if marker_at < 0 and label == "in-game status badge":
            # The visible text is localized by earlier migrations. Anchor to the
            # stable visibility condition and its Text composable instead.
            status_gate = source.find("if (isIngame && !uiHidden && !previewing)")
            status_text = source.find("Text(", status_gate) if status_gate >= 0 else -1
            if status_gate >= 0 and status_text >= 0 and status_text - status_gate <= 1800:
                marker_at = status_text
                print("Management status badge found through its in-game visibility condition.")
        if marker_at < 0:
            raise SystemExit(f"Cannot locate Management {label} label or stable visibility anchor.")
        if container == "Box":
            # The in-game status text lives inside Row -> small indicator Box -> outer badge Box.
            # Select the outer badge Box before the Row, not the inner 7.dp dot.
            row_at = source.rfind("Row(", 0, marker_at)
            container_at = source.rfind("Box(", 0, row_at) if row_at >= 0 else -1
        else:
            container_at = source.rfind(container + "(", 0, marker_at)
        modifier_at = source.find("modifier = Modifier", container_at, marker_at)
        if container_at < 0 or modifier_at < 0:
            raise SystemExit(f"Cannot isolate Management {label} container modifier.")
        boundary = source.find(click_marker, modifier_at, marker_at) if click_marker else marker_at
        if boundary < 0:
            boundary = marker_at
        segment = source[modifier_at:boundary]
        glass = ".blHomeGlass(RoundedCornerShape(20.dp), selected = true)"
        if glass in segment:
            return
        surface_tokens = (".background(", ".border(", ".clip(", ".shadow(", ".drawBehind")
        starts = [segment.find(token) for token in surface_tokens if segment.find(token) >= 0]
        if not starts:
            # There is no old surface left. Add the common glass before the existing
            # content/click modifiers; retain alignment, padding and callbacks.
            insert_at = boundary
            source = source[:insert_at] + glass + "\n                    " + source[insert_at:]
            return
        surface_start = modifier_at + min(starts)
        # Consume contiguous background/border/clip/shadow/drawBehind calls only.
        cursor = surface_start
        while cursor < boundary:
            next_calls = [
                source.find(token, cursor, boundary)
                for token in surface_tokens
                if source.find(token, cursor, boundary) >= 0
            ]
            if not next_calls:
                break
            call_start = min(next_calls)
            if source[cursor:call_start].strip():
                break
            opening = source.find("(", call_start)
            call_end = matching_parenthesis_end(source, opening)
            cursor = call_end
            while cursor < boundary and source[cursor].isspace():
                cursor += 1
        source = source[:surface_start] + glass + "\n                    " + source[cursor:]

    normalize_labeled_surface(
        'text = "Kembali ke pengaturan"',
        "Row",
        ".clickable {",
        "preview return pill",
    )
    source = source.replace("tint = Color(0xFFFFE566),", "tint = Color.White,")
    source = source.replace("color = Color(0xFFFFE566),", "color = Color.White,")
    normalize_labeled_surface(
        'text = "MODE IN-GAME · Geser tombol sesuai HUD game lalu klik SELESAI"',
        "Box",
        None,
        "in-game status badge",
    )
    source = source.replace(
        ".background(Color(0xFFFFD60A), CircleShape)",
        ".background(Color.White, CircleShape)"
    )
    source = source.replace(
        "color = Color(0xFFFFE566),",
        "color = Color.White,"
    )

    # Reset confirmation: locate the real NuxCard inside the reset Dialog,
    # then replace only its shell modifiers and background parameter. This survives
    # upstream layout changes while preserving the Cancel/Reset buttons and callbacks.
    reset_gate = source.find("if (showResetConfirmDialog)")
    reset_dialog = source.find("Dialog(", reset_gate) if reset_gate >= 0 else -1
    reset_dialog_open = source.find("(", reset_dialog) if reset_dialog >= 0 else -1
    reset_dialog_end = matching_parenthesis_end(source, reset_dialog_open) if reset_dialog_open >= 0 else -1
    reset_open = source.find("{", reset_dialog_end) if reset_dialog_end >= 0 else -1
    if reset_open < 0:
        raise SystemExit("Cannot locate the Control Editor reset confirmation Dialog content block.")
    reset_close = matching_brace(source, reset_open)
    reset_card = source.find("NuxCard(", reset_open, reset_close)
    if reset_card < 0:
        raise SystemExit("The reset confirmation Dialog no longer contains its NuxCard shell.")
    reset_card_open = source.find("(", reset_card)
    reset_card_end = matching_parenthesis_end(source, reset_card_open)
    modifier_start = source.find("modifier =", reset_card_open, reset_card_end)
    background_start = source.find("backgroundColor =", modifier_start, reset_card_end)
    if modifier_start < 0 or background_start < 0:
        raise SystemExit("Cannot isolate the reset NuxCard surface modifier and background.")
    background_line_end = source.find("\n", background_start, reset_card_end)
    if background_line_end < 0:
        background_line_end = reset_card_end
    else:
        background_line_end += 1
    reset_surface = """modifier = Modifier
                    .width(320.dp)
                    .background(Color.White.copy(alpha = 0.10f), RoundedCornerShape(16.dp))
                    .border(1.dp, Color.White.copy(alpha = 0.38f), RoundedCornerShape(16.dp)),
                backgroundColor = Color.Transparent,
"""
    if "Color.White.copy(alpha = 0.10f)" not in source[modifier_start:background_line_end]:
        source = source[:modifier_start] + reset_surface + source[background_line_end:]
    print("Management reset confirmation uses the neutral white-glass NuxCard shell.")
    source = source.replace(
        "Color(0xFFE9E4CC)",
        "Color.White.copy(alpha = 0.82f)"
    )
    source = source.replace(
        "backgroundColor = Color(0xFF242424),",
        "backgroundColor = Color.White.copy(alpha = 0.14f),"
    )
    source = source.replace(
        "backgroundColor = Color(0xFFC62828),",
        "backgroundColor = Color.White.copy(alpha = 0.24f),"
    )

    # Ensure every key area uses the same shared glass helper without touching draggable HUD controls.
    required = (
        ".blHomeGlass(RoundedCornerShape(10.dp), selected = isIngame)",
        ".blHomeGlass(RoundedCornerShape(12.dp))",
        ".blHomeGlass(RoundedCornerShape(8.dp), selected = chosen)",
        ".blHomeGlass(RoundedCornerShape(20.dp), selected = true)",
        "screenWidthPx <= 0f || screenHeightPx <= 0f",
        ".coerceIn(0f, 100f)",
        "detectDragGestures(",
        "ControlLayoutManager.saveButtons(context, buttonsList)",
        "onAddButton = {",
        "onAddJoystick = {",
    )
    for token in required:
        if token not in source:
            raise SystemExit("Management editor validation failed: " + token)
    return source


def restyle_toolbar(source: str) -> str:
    source = replace_once(
        source,
        "private val Gold = Color(0xFFBDE8FF)",
        "private val Gold = Color.White",
        "use neutral white accent in editor toolbar"
    )
    source = source.replace("private val Ink = Color(0xFF10202D)", "private val Ink = Color.White")
    source = source.replace("private val BarDark = Color(0xB90A1723)", "private val BarDark = Color.Transparent")
    source = source.replace("private val BarLine = Color(0x88D5F0FF)", "private val BarLine = Color.White.copy(alpha = 0.24f)")
    source = source.replace("private val ButtonDark = Color(0x80415C72)", "private val ButtonDark = Color.White.copy(alpha = 0.08f)")

    source = source.replace("tint = Color(0xFFB8B3A0)", "tint = Color.White")
    source = source.replace(
        "BarIcon(Icons.Outlined.Gamepad, Tr.t(\"Tambah joystick\"), ButtonDark, Gold, onClick = onAddJoystick)",
        "BarIcon(Icons.Outlined.Gamepad, Tr.t(\"Tambah joystick\"), ButtonDark, Color.White, onClick = onAddJoystick)"
    )
    source = source.replace(
        "BarIcon(Icons.Outlined.Gamepad, Tr.t(\"Tambah joystick\"), ButtonDark, Color(0xFFDCECF7), onClick = onAddJoystick)",
        "BarIcon(Icons.Outlined.Gamepad, Tr.t(\"Tambah joystick\"), ButtonDark, Color.White, onClick = onAddJoystick)"
    )
    source = source.replace(
        "BarIcon(Icons.Outlined.RestartAlt, Tr.t(\"Reset\"), Color(0x665C7184), Color(0xFFDCECF7), onClick = onReset)",
        "BarIcon(Icons.Outlined.RestartAlt, Tr.t(\"Reset\"), ButtonDark, Color.White, onClick = onReset)"
    )
    source = source.replace(
        "BarIcon(Icons.Outlined.Save, Tr.t(\"Simpan\"), Color(0xFFDCEFFF), Ink, onClick = onSave)",
        "BarIcon(Icons.Outlined.Save, Tr.t(\"Simpan\"), Color.White.copy(alpha = 0.18f), Color.White, onClick = onSave)"
    )
    source = source.replace(
        "fill = if (gridOn) Gold else ButtonDark,\n                tint = if (gridOn) Ink else Gold,",
        "fill = if (gridOn) Gold else ButtonDark,\n                tint = Color.White,"
    )
    source = source.replace(
        "color = if (uiHidden) Ink else Gold,",
        "color = Color.White,"
    )

    editor_bar_start = source.find("@Composable\nprivate fun EditorBar(")
    bar_icon_start = source.find("@Composable\nprivate fun BarIcon(", editor_bar_start)
    if editor_bar_start < 0 or bar_icon_start < 0:
        raise SystemExit("Cannot locate ControlEditorToolbar.EditorBar.")
    new_editor_bar = """@Composable
private fun EditorBar(modifier: Modifier, line: Color, content: @Composable () -> Unit) {
    Row(
        modifier = modifier
            .blHomeGlass(BarShape)
            // Blank spaces in the floating toolbars must still block taps to draggable controls below.
            .pointerInput(Unit) { detectTapGestures { } }
            .padding(4.dp),
        horizontalArrangement = Arrangement.spacedBy(4.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        content()
    }
}

"""
    source = source[:editor_bar_start] + new_editor_bar + source[bar_icon_start:]

    bar_button_start = source.find("@Composable\nprivate fun BarButton(")
    if bar_button_start < 0:
        raise SystemExit("Cannot locate ControlEditorToolbar.BarButton.")
    new_bar_button = """@Composable
private fun BarButton(fill: Color, onClick: () -> Unit, content: @Composable () -> Unit) {
    Box(
        modifier = Modifier
            .size(34.dp)
            .blHomeGlass(ButtonShape, selected = fill == Gold)
            .background(fill.copy(alpha = 0.10f), ButtonShape)
            .clickable { onClick() },
        contentAlignment = Alignment.Center
    ) {
        content()
    }
}
"""
    source = source[:bar_button_start] + new_bar_button
    if "private fun EditorBar(" not in source or ".blHomeGlass(BarShape)" not in source or ".blHomeGlass(ButtonShape" not in source:
        raise SystemExit("Control toolbar white glass verification failed.")
    return source


def restyle_presets_dialog(source: str) -> str:
    source = add_import(source, "com.israadev.nuxlauncher.ui.screens.blHomeGlass")

    # The dialog shell gets a light translucent edge; individual preset cards sample the same blurred wallpaper.
    source = source.replace(
        "modifier = Modifier.widthIn(max = 560.dp),",
        """modifier = Modifier
            .widthIn(max = 560.dp)
            .background(Color.White.copy(alpha = 0.055f), RoundedCornerShape(20.dp))
            .border(1.dp, Color.White.copy(alpha = 0.26f), RoundedCornerShape(20.dp)),""",
        1
    )

    # Header icon becomes a frosted neutral surface, not amber.
    source = source.replace(".background(Color(0x447AB6D5)),", ".background(Color.White.copy(alpha = 0.16f)),")
    source = source.replace('AmberIcon("gear", if (shortScreen) 18.dp else 22.dp, Color(0xFFDDF3FF))',
                            'AmberIcon("gear", if (shortScreen) 18.dp else 22.dp, Color.White)')
    source = source.replace("Amber.Yellow", "Color.White")
    source = source.replace("Amber.TextDim", "Color.White.copy(alpha = 0.82f)")
    source = source.replace("Amber.TextFaint", "Color.White.copy(alpha = 0.70f)")
    source = source.replace("Amber.Text", "Color.White")

    # Editing banner.
    banner_marker = "if (editingPreset != null)"
    banner_section = source.find(banner_marker)
    banner_style = source.find(".shadow(12.dp, bannerShape, clip = false)", banner_section)
    if banner_style < 0:
        banner_style = source.find(".background(Amber.Yellow.copy(alpha = 0.10f), bannerShape)", banner_section)
    banner_end_anchor = ".padding(12.dp)"
    banner_end = source.find(banner_end_anchor, banner_style)
    if banner_section >= 0 and banner_style >= 0 and banner_end >= 0:
        source = (
            source[:banner_style]
            + ".blHomeGlass(bannerShape, selected = true)\n                            "
            + banner_end_anchor
            + source[banner_end + len(banner_end_anchor):]
        )
    elif ".blHomeGlass(bannerShape, selected = true)" not in source[banner_section:banner_section + 1200]:
        raise SystemExit("Cannot locate the control preset editing banner.")

    # Individual preset cards.
    preset_row_start = source.find("private fun PresetRow(")
    card_style = source.find(".shadow(16.dp, shape, clip = false)", preset_row_start)
    if card_style < 0:
        card_style = source.find(".background(Amber.Fill, shape)", preset_row_start)
    card_end = source.find(".padding(12.dp)", card_style)
    if preset_row_start >= 0 and card_style >= 0 and card_end >= 0:
        source = (
            source[:card_style]
            + ".blHomeGlass(shape, selected = active)\n            "
            + ".padding(12.dp)"
            + source[card_end + len(".padding(12.dp)"):]
        )
    elif ".blHomeGlass(shape, selected = active)" not in source[preset_row_start:preset_row_start + 1800]:
        raise SystemExit("Cannot locate the control preset card surface.")

    if "ControlPresetManager.saveJson" not in source or "ControlLayoutManager.readImport" not in source or "onApply = { askApply(preset) }" not in source:
        raise SystemExit("Control preset actions were altered unexpectedly.")
    return source


# 1) Restore the Management screen to the Dashboard's shared wallpaper / blur composition.
dashboard_path = UI / "DashboardScreen.kt"
dashboard = require(dashboard_path)
dashboard = unwrap_gui_editor_fast_path(dashboard)
liquid_old = 'val liquid = (currentTab == "home" || currentTab == "versions" || AmberUi.style == AmberStyle.LIQUID) && Build.VERSION.SDK_INT >= Build.VERSION_CODES.S'
liquid_new = 'val liquid = (currentTab == "home" || currentTab == "versions" || currentTab == "gui_editor" || AmberUi.style == AmberStyle.LIQUID) && Build.VERSION.SDK_INT >= Build.VERSION_CODES.S'
dashboard = replace_once(dashboard, liquid_old, liquid_new, "enable shared blur backdrop for Management")
if '"gui_editor" -> CustomGuiEditorScreen(' not in dashboard:
    route_anchor = '                            "versions" -> BLVersionsPage('
    if dashboard.count(route_anchor) != 1:
        raise SystemExit("Cannot locate the Versions route to insert Management beside it.")
    route = """                            "gui_editor" -> CustomGuiEditorScreen(
                                onNavigateBack = { currentTab = "settings" },
                                modifier = Modifier.fillMaxSize()
                            )
"""
    dashboard = dashboard.replace(route_anchor, route + route_anchor, 1)

# Preserve the editor's original edge-to-edge canvas rather than applying the camera insets.
dashboard = replace_once(
    dashboard,
    ".padding(start = leftInset, end = rightInset)",
    ".padding(start = if (currentTab == \"gui_editor\") 0.dp else leftInset,\n                        end = if (currentTab == \"gui_editor\") 0.dp else rightInset)",
    "keep Management editor full screen"
)
if re.search(r'(?m)^[ \t]*if[ \t]*\([ \t]*currentTab[ \t]*==[ \t]*"gui_editor"[ \t]*\)', dashboard):
    raise SystemExit("The old Management fast path still bypasses Dashboard wallpaper composition.")
if dashboard.count('"gui_editor" -> CustomGuiEditorScreen(') != 1:
    raise SystemExit("Dashboard must have exactly one shared-composition Management route.")
if 'LocalGlassBackdrop provides (if (liquid) blurBackdrop else null)' not in dashboard:
    raise SystemExit("Management route is not inside the shared glass backdrop provider.")
dashboard_path.write_text(dashboard, encoding="utf-8")


# 2) Match the editor's floating UI to the Home's white translucent glass.
editor_path = UI / "CustomGuiEditorScreen.kt"
editor_path.write_text(restyle_editor(require(editor_path)), encoding="utf-8")

toolbar_path = UI / "ControlEditorToolbar.kt"
toolbar_path.write_text(restyle_toolbar(require(toolbar_path)), encoding="utf-8")

presets_path = JAVA / "ui/dialogs/NuxControlPresetsDialog.kt"
presets_path.write_text(restyle_presets_dialog(require(presets_path)), encoding="utf-8")

print(
    "BOUNTY Launcher 1.2.01: Management now uses the shared blurred secondary user wallpaper, "
    "white Liquid Glass surfaces, clear text and neutral controls. Fixed the gui_editor route "
    "bypassing the backdrop and guarded drag coordinates against zero-sized layouts. "
    "Preserved HUD control gestures, layout persistence and preset actions. No APK was built."
)
