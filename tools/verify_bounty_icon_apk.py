#!/usr/bin/env python3
"""Verify the exact per-ABI user anime icon in the launcher resources embedded in an APK."""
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
if not source.is_file():
    raise SystemExit(f"The expected {variant} user icon source is missing: {source}")
if not apk.is_file() or apk.stat().st_size == 0:
    raise SystemExit(f"APK is missing: {apk}")

try:
    raw = base64.b64decode(source.read_text(encoding="ascii").strip(), validate=True)
    with Image.open(io.BytesIO(raw)) as opened:
        opened.load()
        if opened.format != "WEBP" or opened.width != opened.height:
            raise ValueError(f"Expected a square WebP source, got {opened.format} {opened.size}")
        master = opened.convert("RGBA").resize((512, 512), Image.Resampling.LANCZOS)
except Exception as exc:
    raise SystemExit(f"Could not decode expected {variant} user icon: {exc}") from exc

density_sizes = {
    "mdpi": 48,
    "hdpi": 72,
    "xhdpi": 96,
    "xxhdpi": 144,
    "xxxhdpi": 192,
}
resources = {}
with zipfile.ZipFile(apk) as archive:
    for name in archive.namelist():
        parts = name.split("/")
        if not parts or parts[-1].lower() not in {
            "bl_client_launcher_icon.png",
            "bl_client_launcher_icon.webp",
        }:
            continue
        for part in parts[:-1]:
            if part.startswith("mipmap-"):
                density = part[len("mipmap-"):].split("-")[0].lower()
                if density in density_sizes:
                    if density in resources:
                        raise SystemExit(f"Duplicate packaged {density} launcher icon resources.")
                    resources[density] = name
                break

    missing = sorted(set(density_sizes) - set(resources))
    if missing:
        raise SystemExit(f"Missing packaged BOUNTY launcher icon densities: {missing}")

    for density, pixels in density_sizes.items():
        name = resources[density]
        expected = master.resize((pixels, pixels), Image.Resampling.LANCZOS)
        try:
            with Image.open(io.BytesIO(archive.read(name))) as packaged:
                packaged.load()
                actual = packaged.convert("RGBA")
        except Exception as exc:
            raise SystemExit(f"Cannot read packaged {density} launcher icon {name}: {exc}") from exc

        if actual.size != (pixels, pixels):
            raise SystemExit(
                f"Packaged {density} icon has size {actual.size}; expected {(pixels, pixels)}."
            )
        if ImageChops.difference(actual, expected).getbbox() is not None:
            raise SystemExit(
                f"The APK's {density} launcher icon does not match the exact {variant} user image."
            )

print(
    f"Verified the exact user-provided {variant} anime icon in all "
    f"{len(density_sizes)} Android launcher densities."
)
