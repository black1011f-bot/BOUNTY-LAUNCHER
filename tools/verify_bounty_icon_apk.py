#!/usr/bin/env python3
"""Verify the exact per-ABI user anime icon is embedded in a built BOUNTY Launcher APK."""
import base64
import io
import sys
import zipfile
from pathlib import Path
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
if len(sys.argv) != 3 or sys.argv[1].lower() not in {"arm64", "armv7"}:
    raise SystemExit("Usage: verify_bounty_icon_apk.py arm64|armv7 path/to.apk")
variant = sys.argv[1].lower()
apk = Path(sys.argv[2])
source = ROOT / f"BL-CLIENT-ANDROID/assets/bounty_launcher_icon_{variant}.webp.b64"
if not apk.is_file() or apk.stat().st_size == 0:
    raise SystemExit(f"APK is missing: {apk}")
raw = base64.b64decode(source.read_text(encoding="ascii").strip(), validate=True)
with Image.open(io.BytesIO(raw)) as im:
    expected = im.convert("RGBA").resize((512, 512), Image.Resampling.LANCZOS)
with zipfile.ZipFile(apk) as archive:
    candidates = [n for n in archive.namelist() if n.endswith("/bl_client_icon.png")]
    if len(candidates) != 1:
        raise SystemExit(f"Expected exactly one embedded BOUNTY master icon, found {candidates}")
    with Image.open(io.BytesIO(archive.read(candidates[0]))) as im:
        actual = im.convert("RGBA")
    if actual.size != (512, 512) or ImageChops.difference(actual, expected).getbbox() is not None:
        raise SystemExit(f"The APK does not contain the exact {variant} user icon.")
    mipmaps = [n for n in archive.namelist() if n.endswith("/bl_client_launcher_icon.png")]
    required = {"mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"}
    found = {part.split("-")[1].split("/")[0] for n in mipmaps for part in n.split("/") if part.startswith("mipmap-")}
    if not required.issubset(found):
        raise SystemExit(f"Missing density-specific BOUNTY launcher icons: required {sorted(required)}, found {sorted(found)}")
print(f"Verified the exact user-provided {variant} anime icon in {apk.name}; mipmap densities: {len(mipmaps)}.")
