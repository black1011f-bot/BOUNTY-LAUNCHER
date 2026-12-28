#!/usr/bin/env python3
"""Install the exact user-supplied anime launcher icon for the requested Android ABI."""
import base64
import io
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
RES = APP / "src/main/res"
variant = sys.argv[1].lower() if len(sys.argv) > 1 else "arm64"
if variant not in {"arm64", "armv7"}:
    raise SystemExit("Usage: apply_bounty_icon.py arm64|armv7")

source = ROOT / f"BL-CLIENT-ANDROID/assets/bounty_launcher_icon_{variant}.webp.b64"
if not source.is_file() or source.stat().st_size == 0:
    raise SystemExit(f"The exact user-supplied {variant} icon is missing: {source}")
try:
    raw = base64.b64decode(source.read_text(encoding="ascii").strip(), validate=True)
    with Image.open(io.BytesIO(raw)) as opened:
        opened.load()
        if opened.format != "WEBP" or opened.width < 96 or opened.height < 96 or opened.width != opened.height:
            raise ValueError(f"Expected a square WebP >=96px, got {opened.format} {opened.size}")
        image = opened.convert("RGBA")
except Exception as exc:
    raise SystemExit(f"Could not decode the exact user-supplied {variant} icon: {exc}") from exc

image = image.resize((512, 512), Image.Resampling.LANCZOS)
if image.getbbox() is None or max(hi - lo for lo, hi in image.convert("RGB").getextrema()) < 2:
    raise SystemExit("The selected user icon is blank or fully transparent.")

drawable = RES / "drawable-nodpi"
drawable.mkdir(parents=True, exist_ok=True)
image.save(drawable / "bl_client_icon.png", format="PNG", optimize=True)
manifest = APP / "src/main/AndroidManifest.xml"
if not manifest.is_file():
    raise SystemExit("AndroidManifest.xml is missing.")
manifest_text = manifest.read_text(encoding="utf-8")
if "@mipmap/ic_launcher" in manifest_text or "@mipmap/ic_launcher_round" in manifest_text:
    raise SystemExit("An upstream/generated icon is still wired into the Android manifest.")
if manifest_text.count("@mipmap/bl_client_launcher_icon") < 6:
    raise SystemExit("The main application and import aliases do not all use the BOUNTY icon.")

for density, pixels in (("mdpi",48),("hdpi",72),("xhdpi",96),("xxhdpi",144),("xxxhdpi",192)):
    target_dir = RES / f"mipmap-{density}"
    target_dir.mkdir(parents=True, exist_ok=True)
    stale_xml = target_dir / "bl_client_launcher_icon.xml"
    if stale_xml.exists():
        stale_xml.unlink()
    image.resize((pixels,pixels), Image.Resampling.LANCZOS).save(
        target_dir / "bl_client_launcher_icon.png", format="PNG", optimize=True
    )

checks = [drawable / "bl_client_icon.png"] + [
    RES / f"mipmap-{density}" / "bl_client_launcher_icon.png"
    for density in ("mdpi","hdpi","xhdpi","xxhdpi","xxxhdpi")
]
if any(not p.is_file() or p.stat().st_size == 0 for p in checks):
    raise SystemExit("One or more user-icon resources were not generated.")
print(f"Verified the user's distinct {variant} anime icon: 512px master and five Android density resources.")
