from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
import sys

root = Path.cwd()
target = root / "BOUNTY-LAUNCHER-Prism-source.zip"
excluded = {
    ".git", "build", "install", "install-portable", "External",
    "vcpkg_installed", "bounty-overlay", ".cache", "out",
}
with ZipFile(target, "w", ZIP_DEFLATED, compresslevel=7) as archive:
    for path in root.rglob("*"):
        relative = path.relative_to(root)
        if any(part in excluded for part in relative.parts):
            continue
        if path.is_file() and path != target:
            archive.write(path, Path("BOUNTY-LAUNCHER-Prism") / relative)
print(f"Created {target} ({target.stat().st_size} bytes)")
