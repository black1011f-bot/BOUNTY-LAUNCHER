#!/usr/bin/env python3
"""BL-Client 1.0.33 TEST: complete native redesign of the Versions section."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens"
OLD_SCREEN = JAVA / "BLInstalledVersions.kt"
NEW_SCREEN = ROOT / "BL-CLIENT-ANDROID/BLVersionsScreen.kt"
VERSION_FILE = ROOT / "BL_CLIENT_VERSION"


def main() -> None:
    if not OLD_SCREEN.is_file():
        raise SystemExit("Required Versions source is missing: " + str(OLD_SCREEN))
    if not NEW_SCREEN.is_file():
        raise SystemExit("Redesigned Versions source is missing: " + str(NEW_SCREEN))

    old = OLD_SCREEN.read_text(encoding="utf-8")
    marker = "fun BLVersionsPage("
    if old.count(marker) != 1:
        raise SystemExit(
            "Expected exactly one existing BLVersionsPage declaration; found "
            + str(old.count(marker))
        )

    # Keep the existing installed-version picker dialog and its card helpers intact.
    old = old.replace(marker, "private fun BLVersionsPageLegacy(", 1)
    OLD_SCREEN.write_text(old, encoding="utf-8")

    JAVA.mkdir(parents=True, exist_ok=True)
    (JAVA / "BLVersionsScreen.kt").write_text(
        NEW_SCREEN.read_text(encoding="utf-8"), encoding="utf-8"
    )

    version = VERSION_FILE.read_text(encoding="utf-8").strip()
    if version not in {"1.0.32", "1.0.33", "1.0.34"}:
        raise SystemExit("Expected BL_CLIENT_VERSION 1.0.32, 1.0.33 or 1.0.34, found " + repr(version))
    VERSION_FILE.write_text("1.0.33\n", encoding="utf-8")

    print("BL-Client 1.0.33 TEST: full Versions UI, category filters, build management and animated winter scene installed.")


if __name__ == "__main__":
    main()
