#!/usr/bin/env python3
"""Install the exact user-provided BOUNTY CLIENT icon for both Android ABIs."""
import sys
import re
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app/src/main/res"
SOURCE = ROOT / "BL-CLIENT-ANDROID/assets/bounty_client_app_icon.webp"

variant = sys.argv[1].lower() if len(sys.argv) > 1 else "arm64"
if variant not in {"arm64", "armv7"}:
    raise SystemExit("Usage: apply_bounty_icon.py arm64|armv7")

if not SOURCE.is_file() or SOURCE.stat().st_size == 0:
    raise SystemExit(f"User BOUNTY icon is missing: {SOURCE}")

try:
    with Image.open(SOURCE) as opened:
        opened.load()
        if opened.format not in {"WEBP", "PNG"}:
            raise ValueError(f"unsupported image format {opened.format!r}")
        if opened.width < 48 or opened.height < 48 or opened.width != opened.height:
            raise ValueError(f"expected a square icon of at least 48px, got {opened.size}")
        image = opened.convert("RGBA")
except Exception as exc:
    raise SystemExit(f"Could not decode the exact user-provided BOUNTY icon: {exc}") from exc

image = image.resize((512, 512), Image.Resampling.LANCZOS)
if image.getbbox() is None:
    raise SystemExit("The supplied BOUNTY app icon is fully transparent.")
ranges = image.convert("RGB").getextrema()
if max(hi - lo for lo, hi in ranges) < 2:
    raise SystemExit("The supplied BOUNTY app icon looks blank.")

drawable = APP / "drawable-nodpi"
drawable.mkdir(parents=True, exist_ok=True)
image.save(drawable / "bl_client_icon.png", format="PNG", optimize=True)

# Android originally points at ic_launcher/ic_launcher_round. Creating a differently named
# resource alone does not change the icon shown by the launcher. Redirect all manifest
# icon references to the resource generated from the exact user-provided image.
manifest = APP.parent / "AndroidManifest.xml"
if not manifest.is_file():
    raise SystemExit(f"Android manifest is missing: {manifest}")
manifest_text = manifest.read_text(encoding="utf-8")
manifest_text, manifest_icon_count = re.subn(
    r"@mipmap/ic_launcher(?:_round)?\b",
    "@mipmap/bl_client_launcher_icon",
    manifest_text,
)
if manifest_icon_count < 2:
    raise SystemExit(
        "Could not redirect both application icon declarations to the BOUNTY icon; "
        f"updated only {manifest_icon_count} manifest references."
    )
if "@mipmap/ic_launcher" in manifest_text or "@mipmap/ic_launcher_round" in manifest_text:
    raise SystemExit("A launcher component still references the upstream icon.")
manifest.write_text(manifest_text, encoding="utf-8")

for density, pixels in (("mdpi",48),("hdpi",72),("xhdpi",96),("xxhdpi",144),("xxxhdpi",192)):
    target_dir = APP / f"mipmap-{density}"
    target_dir.mkdir(parents=True, exist_ok=True)
    stale_xml = target_dir / "bl_client_launcher_icon.xml"
    if stale_xml.exists():
        stale_xml.unlink()
    image.resize((pixels,pixels), Image.Resampling.LANCZOS).save(
        target_dir / "bl_client_launcher_icon.png", format="PNG", optimize=True
    )

checks = [drawable / "bl_client_icon.png"] + [
    APP / f"mipmap-{density}" / "bl_client_launcher_icon.png"
    for density in ("mdpi","hdpi","xhdpi","xxhdpi","xxxhdpi")
]
if any(not file.is_file() or file.stat().st_size == 0 for file in checks):
    raise SystemExit("BOUNTY icon resources are missing after generation.")

print(f"Verified exact user BOUNTY CLIENT icon for {variant}; generated 512px source and 5 density mipmaps.")
