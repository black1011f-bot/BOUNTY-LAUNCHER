#!/usr/bin/env python3
"""Apply the actual BOUNTY CLIENT 1.2.0 patch chain and validate the resulting source tree.

This is a compile-only CI check. The exact user video is intentionally skipped here;
the dedicated APK build downloads and hashes it before packaging.
"""
from pathlib import Path
import os
import subprocess
import sys
import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/build-bounty-client-android-1.2.0.yml"
VERSION_FILE = ROOT / "BL_CLIENT_VERSION"

PREFIXES = ("Validate ", "Apply ", "Replace ", "Decode ", "Rebuild ", "Finalize ", "Fix ", "Remove ")
SKIP_EXACT = {
    "Download the exact user video with original audio",
    "Build isolated BOUNTY Launcher 1.2.0 feature-test APK",
    "Verify isolated feature-test ARM64 APK",
    "Stage isolated ARM64 test APK",
    "Upload BOUNTY Launcher 1.2.0 ARM64 test APK",
}

def run_step(name: str, command: str) -> None:
    print(f"\n===== {name} =====", flush=True)
    env = os.environ.copy()
    env["GITHUB_REF_NAME"] = "bounty-client-release"
    subprocess.run(
        ["bash", "-e", "-o", "pipefail", "-c", command],
        cwd=ROOT,
        env=env,
        check=True,
    )

def main() -> None:
    if not WORKFLOW.is_file():
        raise SystemExit(f"Build workflow not found: {WORKFLOW}")
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    steps = workflow["jobs"]["build"]["steps"]

    selected = []
    for step in steps:
        name = step.get("name", "")
        command = step.get("run")
        if not command or name in SKIP_EXACT:
            continue
        if name.startswith(PREFIXES):
            selected.append((name, command))

    if not selected:
        raise SystemExit("No patch steps found in the 1.2.0 build workflow.")

    print(f"Applying {len(selected)} build-workflow steps; user video download is skipped for this compile-only check.", flush=True)
    for name, command in selected:
        run_step(name, command)

    version = VERSION_FILE.read_text(encoding="utf-8").strip()
    if version != "1.2.0":
        raise SystemExit(f"Patch chain finished at version {version}, expected 1.2.0.")

    app = ROOT / "third_party/AmberLauncher/app"
    required = [
        app / "src/main/java/com/israadev/nuxlauncher/ui/components/BLScrollReveal.kt",
        app / "src/main/java/com/israadev/nuxlauncher/BLClientBMenu.kt",
        app / "src/main/java/com/israadev/nuxlauncher/ui/screens/BLVersionsScreen.kt",
        app / "src/main/java/com/israadev/nuxlauncher/ui/control/BLFeaturesOverlay.kt",
    ]
    missing = [str(p.relative_to(ROOT)) for p in required if not p.is_file()]
    if missing:
        raise SystemExit("Patched Android sources are missing:\n" + "\n".join(missing))

    # Assert that the Control Editor has not been given scroll-entry motion.
    editor = app / "src/main/java/com/israadev/nuxlauncher/ui/screens/CustomGuiEditorScreen.kt"
    if editor.is_file() and "blScrollReveal" in editor.read_text(encoding="utf-8"):
        raise SystemExit("Control Editor unexpectedly contains scroll-entry animation.")

    print("\nBOUNTY CLIENT 1.2.0 patch chain applied. Starting Android compilation.", flush=True)

if __name__ == "__main__":
    main()
