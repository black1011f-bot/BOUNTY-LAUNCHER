#!/usr/bin/env python3
"""BL-CLIENT 1.0.41 TEST follow-up: lock shared update actions to monochrome Dark Glass."""
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
java = root / "third_party/AmberLauncher/app/src/main/java/com/israadev/nuxlauncher"

def read(rel):
    p = java / rel
    if not p.is_file():
        raise SystemExit("Missing source: " + str(p))
    return p.read_text(encoding="utf-8")

def write(rel, data):
    (java / rel).write_text(data, encoding="utf-8")

dialogs = read("ui/components/AmberDialogs.kt")
for name, target in (("Primary", "Amber.Yellow"), ("Danger", "Amber.Danger")):
    pattern = re.compile(r"(?m)^(\s*AmberButtonStyle\." + name + r"\s*->\s*)Color\(0x[0-9A-Fa-f]{8}\)\s*$")
    dialogs, count = pattern.subn(lambda m: m.group(1) + target, dialogs, count=1)
    if count != 1 and (f"AmberButtonStyle.{name} -> {target}") not in dialogs:
        raise SystemExit("Could not normalize AmberButtonStyle." + name)
if "else -> Amber.Ink" not in dialogs:
    raise SystemExit("Primary button black-label token is missing")
write("ui/components/AmberDialogs.kt", dialogs)

theme = read("ui/theme/AmberUi.kt")
new = """    fun setStyle(id: String?) {
        // BL-CLIENT 1.0.41 fixes the entire app to the same Dark Glass 5 surface system.
        style = AmberStyle.DEFAULT
    }"""
pattern = re.compile(r"(?ms)^(    )fun setStyle\(id: String\?\)\s*\{.*?^    \}")
match = pattern.search(theme)
if match:
    theme = theme[:match.start()] + new + theme[match.end():]
elif new not in theme:
    raise SystemExit("Could not locate setStyle() to lock the shared Dark Glass mode.")
write("ui/theme/AmberUi.kt", theme)

check = read("ui/components/AmberDialogs.kt")
if "AmberButtonStyle.Primary -> Amber.Yellow" not in check or "AmberButtonStyle.Danger -> Amber.Danger" not in check:
    raise SystemExit("Update window button palette validation failed")
if "fun setStyle(id: String?)" not in read("ui/theme/AmberUi.kt") or "style = AmberStyle.DEFAULT" not in read("ui/theme/AmberUi.kt"):
    raise SystemExit("Dark Glass style lock validation failed")
print("BL-CLIENT 1.0.41 shared update-dialog primary buttons are white with black text; all panels use fixed Dark Glass 5 mode.")
