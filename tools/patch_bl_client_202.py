#!/usr/bin/env python3
"""New World Craft 1.2.02: force every Material Slider and RangeSlider component to pure black."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "third_party/AmberLauncher/app/src/main/java/com/israadev/nuxlauncher"

BLACK_SLIDER_COLORS = """SliderDefaults.colors(
        thumbColor = Color(0xFF000000),
        activeTrackColor = Color(0xFF000000),
        activeTickColor = Color(0xFF000000),
        inactiveTrackColor = Color(0xFF000000),
        inactiveTickColor = Color(0xFF000000),
        disabledThumbColor = Color(0xFF000000),
        disabledActiveTrackColor = Color(0xFF000000),
        disabledInactiveTrackColor = Color(0xFF000000)
    )"""


def code_calls(source: str):
    """Find real Slider/RangeSlider calls, skipping Kotlin comments and string literals."""
    calls = []
    i = 0
    state = "code"
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""

        if state == "code":
            if source.startswith('"""', i):
                state = "raw"
                i += 3
                continue
            if ch == '"':
                state = "string"
                i += 1
                continue
            if ch == "'":
                state = "char"
                i += 1
                continue
            if ch == "/" and nxt == "/":
                state = "line"
                i += 2
                continue
            if ch == "/" and nxt == "*":
                state = "block"
                i += 2
                continue
            if ch.isalpha() or ch == "_":
                start = i
                i += 1
                while i < len(source) and (source[i].isalnum() or source[i] == "_"):
                    i += 1
                name = source[start:i]
                if name in ("Slider", "RangeSlider"):
                    j = i
                    while j < len(source) and source[j].isspace():
                        j += 1
                    if j < len(source) and source[j] == "(":
                        calls.append((name, j))
                continue
            i += 1
            continue

        if state == "string":
            if ch == "\\":
                i += 2
                continue
            if ch == '"':
                state = "code"
        elif state == "raw":
            if source.startswith('"""', i):
                state = "code"
                i += 3
                continue
        elif state == "char":
            if ch == "\\":
                i += 2
                continue
            if ch == "'":
                state = "code"
        elif state == "line":
            if ch == "\n":
                state = "code"
        elif state == "block":
            if ch == "*" and nxt == "/":
                state = "code"
                i += 2
                continue
        i += 1
    return calls


def call_arguments(source: str, opening: int):
    """Return the matching close paren and top-level argument spans for one Kotlin call."""
    depth_paren = 1
    depth_brace = 0
    depth_bracket = 0
    state = "code"
    start = opening + 1
    segments = []
    i = opening + 1

    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""

        if state == "code":
            if source.startswith('"""', i):
                state = "raw"
                i += 3
                continue
            if ch == '"':
                state = "string"
                i += 1
                continue
            if ch == "'":
                state = "char"
                i += 1
                continue
            if ch == "/" and nxt == "/":
                state = "line"
                i += 2
                continue
            if ch == "/" and nxt == "*":
                state = "block"
                i += 2
                continue
            if ch == "(":
                depth_paren += 1
            elif ch == ")":
                depth_paren -= 1
                if depth_paren == 0:
                    if source[start:i].strip():
                        segments.append((start, i))
                    return i, segments
            elif ch == "{":
                depth_brace += 1
            elif ch == "}":
                depth_brace = max(0, depth_brace - 1)
            elif ch == "[":
                depth_bracket += 1
            elif ch == "]":
                depth_bracket = max(0, depth_bracket - 1)
            elif ch == "," and depth_paren == 1 and depth_brace == 0 and depth_bracket == 0:
                segments.append((start, i))
                start = i + 1
        elif state == "string":
            if ch == "\\":
                i += 2
                continue
            if ch == '"':
                state = "code"
        elif state == "raw":
            if source.startswith('"""', i):
                state = "code"
                i += 3
                continue
        elif state == "char":
            if ch == "\\":
                i += 2
                continue
            if ch == "'":
                state = "code"
        elif state == "line":
            if ch == "\n":
                state = "code"
        elif state == "block":
            if ch == "*" and nxt == "/":
                state = "code"
                i += 2
                continue
        i += 1

    raise SystemExit("Unclosed Slider/RangeSlider call; refusing to alter malformed Kotlin.")


def apply_black_slider_colors(source: str, path: Path) -> tuple[str, int]:
    calls = code_calls(source)
    changed = 0
    # Work from right to left so edits do not invalidate offsets of earlier calls.
    for _name, opening in reversed(calls):
        closing, segments = call_arguments(source, opening)
        color_segments = []
        for start, end in segments:
            trimmed = source[start:end].strip()
            if trimmed.startswith("colors") and re.match("^colors", trimmed):
                color_segments.append((start, end, trimmed))
        if len(color_segments) > 1:
            raise SystemExit(f"Multiple top-level colors arguments in slider call in {path}.")
        if color_segments:
            start, end, trimmed = color_segments[0]
            raw = source[start:end]
            leading = raw[:len(raw) - len(raw.lstrip())]
            trailing = raw[len(raw.rstrip()):]
            source = source[:start] + leading + "colors = " + BLACK_SLIDER_COLORS + trailing + source[end:]
        else:
            # Append a colors argument after existing top-level arguments. These values
            # were previously referenced without being initialized, causing a NameError
            # whenever a Slider/RangeSlider did not already define colors.
            body = source[opening + 1:closing]
            trimmed_body = body.rstrip()
            needs_comma = bool(trimmed_body) and not trimmed_body.endswith(",")
            insertion_index = opening + 1 + len(trimmed_body)
            trailing = body[len(trimmed_body):]
            if chr(10) in body:
                last_line = trimmed_body.split(chr(10))[-1]
                param_indent = last_line[:len(last_line) - len(last_line.lstrip())]
                if not param_indent:
                    line_start = source.rfind(chr(10), 0, opening) + 1
                    call_indent = source[line_start:opening]
                    call_indent = call_indent[:len(call_indent) - len(call_indent.lstrip())]
                    param_indent = call_indent + "    "
                palette = BLACK_SLIDER_COLORS.replace(chr(10), chr(10) + param_indent)
                insert = ("," if needs_comma else "") + chr(10) + param_indent + "colors = " + palette + ","
            else:
                palette = BLACK_SLIDER_COLORS.replace(chr(10), " ")
                insert = (", " if needs_comma else " ") + "colors = " + palette
            source = source[:insertion_index] + insert + trailing + source[closing:]
        changed += 1

    if changed:
        for import_line in ("import androidx.compose.material3.SliderDefaults", "import androidx.compose.ui.graphics.Color"):
            if import_line not in source:
                first = source.find(chr(10))
                if first < 0:
                    raise SystemExit("Cannot add slider color imports to " + str(path))
                source = source[:first + 1] + chr(10) + import_line + chr(10) + source[first + 1:]
    return source, changed


def verify(source: str, path: Path) -> int:
    calls = code_calls(source)
    for name, opening in calls:
        closing, segments = call_arguments(source, opening)
        colors = [
            source[start:end].strip()
            for start, end in segments
            if source[start:end].strip().startswith("colors")
        ]
        if len(colors) != 1 or "SliderDefaults.colors(" not in colors[0]:
            raise SystemExit(f"{name} in {path} does not use the shared black slider palette.")
        for color_name in (
            "thumbColor",
            "activeTrackColor",
            "activeTickColor",
            "inactiveTrackColor",
            "inactiveTickColor",
            "disabledThumbColor",
            "disabledActiveTrackColor",
            "disabledInactiveTrackColor",
        ):
            expected = color_name + " = Color(0xFF000000)"
            if expected not in colors[0]:
                raise SystemExit(f"{name} in {path} is missing the pure-black slider color: {expected}")
    return len(calls)


if not JAVA.is_dir():
    raise SystemExit("Generated Android Kotlin source tree is missing.")

files_changed = 0
sliders_updated = 0
sliders_verified = 0
for path in sorted(JAVA.rglob("*.kt")):
    source = path.read_text(encoding="utf-8")
    updated, count = apply_black_slider_colors(source, path)
    if updated != source:
        path.write_text(updated, encoding="utf-8")
        files_changed += 1
        sliders_updated += count

# Verify every standard Compose Slider and RangeSlider in every generated launcher
# screen, modal, dialog, settings window and overlay uses the same graphite palette.
for path in sorted(JAVA.rglob("*.kt")):
    sliders_verified += verify(path.read_text(encoding="utf-8"), path)

if sliders_verified == 0:
    raise SystemExit("No Compose sliders were found; global black slider patch did not apply.")

print(
    f"New World Craft 1.2.02: black slider palette applied to {sliders_updated} "
    f"Slider/RangeSlider controls in {files_changed} Kotlin files; "
    f"{sliders_verified} controls verified across the complete app UI source tree."
)
