#!/usr/bin/env python3
"""Verify the exact user-provided launcher icon by inspecting decoded APK images.
Do not depend on aapt's human-readable resource-table formatting: AGP versions
may change that output and optimize resource names.
"""
import base64
import io
import sys
import zipfile
from pathlib import Path
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
if len(sys.argv) != 4 or sys.argv[1].lower() not in {"arm64", "armv7"}:
    raise SystemExit("Usage: verify_bounty_icon_apk.py arm64|armv7 path/to.apk path/to/aapt")

variant = sys.argv[1].lower()
apk = Path(sys.argv[2])
source = ROOT / f"BL-CLIENT-ANDROID/assets/bounty_launcher_icon_{variant}.webp.b64"
if not source.is_file() or not apk.is_file() or apk.stat().st_size == 0:
    raise SystemExit("The expected icon source or APK is missing.")

try:
    raw = base64.b64decode(source.read_text(encoding="ascii").strip(), validate=True)
    with Image.open(io.BytesIO(raw)) as opened:
        opened.load()
        if opened.format != "WEBP" or opened.width != opened.height:
            raise ValueError(f"Expected square WebP, got {opened.format} {opened.size}")
        master = opened.convert("RGBA").resize((512, 512), Image.Resampling.LANCZOS)
except Exception as exc:
    raise SystemExit(f"Could not decode expected {variant} user icon: {exc}") from exc

density_sizes = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
with zipfile.ZipFile(apk) as archive:
    candidates = [n for n in archive.namelist()
                  if n.lower().endswith((".png", ".webp")) and not n.endswith("/")]
    decoded = []
    for name in candidates:
        try:
            with Image.open(io.BytesIO(archive.read(name))) as im:
                im.load()
                decoded.append((name, im.convert("RGBA")))
        except Exception:
            continue

    for density, pixels in density_sizes.items():
        expected = master.resize((pixels, pixels), Image.Resampling.LANCZOS)
        matches = [name for name, actual in decoded
                   if actual.size == (pixels, pixels)
                   and ImageChops.difference(actual, expected).getbbox() is None]
        if not matches:
            raise SystemExit(
                f"No packaged {density} ({pixels}x{pixels}) image matches the exact {variant} user icon."
            )
        print(f"Verified {density}: {matches[0]} ({pixels}x{pixels})")

print(f"Verified exact user-provided {variant} anime icon in all five Android densities.")
