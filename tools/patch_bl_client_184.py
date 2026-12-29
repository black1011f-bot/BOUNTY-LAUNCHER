#!/usr/bin/env python3
"""Guard TouchCharInput against TextView callbacks during EditText superclass construction."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "third_party/AmberLauncher/app/src/main/java/com/israadev/nuxlauncher/core/game/input/TouchCharInput.kt"


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0:
        if new in source:
            return source
        raise SystemExit(f"{label}: expected anchor not found in {SOURCE}")
    if count != 1:
        raise SystemExit(f"{label}: expected one anchor, found {count} in {SOURCE}")
    return source.replace(old, new, 1)


def main() -> None:
    if not SOURCE.is_file():
        raise SystemExit(f"AmberLauncher input source is missing: {SOURCE}")
    text = SOURCE.read_text(encoding="utf-8")

    text = replace_once(
        text,
        "    private var mIsDoingInternalChanges = false",
        "    // EditText can call this override from its superclass constructor, before subclass init runs.\n"
        "    // Keep text handling disabled until setup() has completed.\n"
        "    private var mInputReady = false\n"
        "    private var mIsDoingInternalChanges = false",
        "declare constructor callback guard",
    )
    text = replace_once(
        text,
        "    init {\n        setup()\n    }",
        "    init {\n        setup()\n        mInputReady = true\n    }",
        "enable text handling after setup",
    )
    text = replace_once(
        text,
        "        super.onTextChanged(text, start, lengthBefore, lengthAfter)\n"
        "        if (mIsDoingInternalChanges) return",
        "        super.onTextChanged(text, start, lengthBefore, lengthAfter)\n"
        "        // Ignore the callback raised while Android's EditText superclass is still constructing.\n"
        "        if (!mInputReady) return\n"
        "        if (mIsDoingInternalChanges) return",
        "guard early onTextChanged callback",
    )

    callback_start = text.index("    override fun onTextChanged(")
    callback_end = text.find("\n    }", callback_start)
    callback = text[callback_start:callback_end]
    required = (
        "super.onTextChanged(text, start, lengthBefore, lengthAfter)",
        "if (!mInputReady) return",
        "if (mIsDoingInternalChanges) return",
    )
    positions = [callback.find(token) for token in required]
    if min(positions) < 0 or positions != sorted(positions):
        raise SystemExit("TouchCharInput callback guard is missing or is not before subclass field access.")
    if "setup()\n        mInputReady = true" not in text:
        raise SystemExit("TouchCharInput callback guard is enabled before setup() completes.")

    SOURCE.write_text(text, encoding="utf-8")
    print("TouchCharInput now ignores Android's superclass-construction text callback; normal IME input remains enabled after setup().")


if __name__ == "__main__":
    main()
