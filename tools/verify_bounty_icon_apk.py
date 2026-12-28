#!/usr/bin/env python3
"""Verify the exact user-provided launcher icon through APK resource-table paths.
AGP resource filename optimization may rename ZIP paths, so ZIP filenames alone
are not reliable. Resolve the mipmap resource and density files through aapt.
"""
import base64
import io
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
if len(sys.argv) != 4 or sys.argv[1].lower() not in {"arm64", "armv7"}:
    raise SystemExit("Usage: verify_bounty_icon_apk.py arm64|armv7 path/to.apk path/to/aapt")

variant = sys.argv[1].lower()
apk = Path(sys.argv[2])
aapt = Path(sys.argv[3])
source = ROOT / f"BL-CLIENT-ANDROID/assets/bounty_launcher_icon_{variant}.webp.b64"
if not source.is_file():
    raise SystemExit(f"The expected {variant} user icon source is missing: {source}")
if not apk.is_file() or apk.stat().st_size == 0:
    raise SystemExit(f"APK is missing: {apk}")
if not aapt.is_file():
    raise SystemExit(f"Android aapt executable is missing: {aapt}")

try:
    raw = base64.b64decode(source.read_text(encoding="ascii").strip(), validate=True)
    with Image.open(io.BytesIO(raw)) as opened:
        opened.load()
        if opened.format != "WEBP" or opened.width != opened.height:
            raise ValueError(f"Expected a square WebP source, got {opened.format} {opened.size}")
        master = opened.convert("RGBA").resize((512, 512), Image.Resampling.LANCZOS)
except Exception as exc:
    raise SystemExit(f"Could not decode expected {variant} user icon: {exc}") from exc

density_sizes = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
density_pattern = re.compile(r"\bconfig\s*\(?\s*(mdpi|hdpi|xhdpi|xxhdpi|xxxhdpi)(?:-v[0-9]+)?\s*\)?\s*:")
resource_pattern = re.compile(r"\bmipmap/bl_client_launcher_icon:")
file_pattern = re.compile(r"\(file\)\s+(\S+)")

try:
    dump = subprocess.run(
        [str(aapt), "dump", "resources", str(apk)],
        check=True, capture_output=True, text=True, errors="replace",
    ).stdout
except subprocess.CalledProcessError as exc:
    raise SystemExit(
        "aapt could not read the APK resource table.\n"
        + (exc.stdout or "")[-4000:] + "\n" + (exc.stderr or "")[-4000:]
    ) from exc

resource_paths = {}
in_target_resource = False
current_density = None
for line in dump.splitlines():
    is_target = resource_pattern.search(line) is not None
    if is_target:
        in_target_resource = True
    elif in_target_resource and "spec resource " in line:
        in_target_resource = False
        current_density = None
    if not in_target_resource:
        continue
    config = density_pattern.search(line)
    if config:
        current_density = config.group(1)
        continue
    file_match = file_pattern.search(line)
    if file_match and current_density:
        path = file_match.group(1)
        previous = resource_paths.get(current_density)
        if previous and previous != path:
            raise SystemExit(f"Multiple packaged paths found for {current_density}: {previous}, {path}")
        resource_paths[current_density] = path

missing = sorted(set(density_sizes) - set(resource_paths))
if missing:
    relevant = [
        line for line in dump.splitlines()
        if "mipmap/bl_client_launcher_icon" in line or "config " in line
    ]
    raise SystemExit(
        f"The APK resource table does not expose all required icon densities: {missing}.\n"
        "Relevant aapt output:\n" + "\n".join(relevant[-40:])
    )

with zipfile.ZipFile(apk) as archive:
    names = set(archive.namelist())
    for density, pixels in density_sizes.items():
        name = resource_paths[density]
        if name not in names:
            raise SystemExit(f"The APK resource table points to {name}, but that file is absent from the APK.")
        expected = master.resize((pixels, pixels), Image.Resampling.LANCZOS)
        try:
            with Image.open(io.BytesIO(archive.read(name))) as packaged:
                packaged.load()
                actual = packaged.convert("RGBA")
        except Exception as exc:
            raise SystemExit(f"Cannot read packaged {density} launcher icon {name}: {exc}") from exc
        if actual.size != (pixels, pixels):
            raise SystemExit(f"Packaged {density} icon has size {actual.size}; expected {(pixels, pixels)}.")
        if ImageChops.difference(actual, expected).getbbox() is not None:
            raise SystemExit(f"The APK's {density} launcher icon does not match the exact {variant} user image.")
        print(f"Verified {density}: {name} ({pixels}x{pixels})")

print(
    f"Verified the exact user-provided {variant} anime icon in all "
    f"{len(density_sizes)} Android launcher densities via the APK resource table."
)
