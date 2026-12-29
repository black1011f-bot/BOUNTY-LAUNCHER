#!/usr/bin/env python3
"""Prepare the exact user-uploaded launcher icon from the committed local asset."""
from pathlib import Path
import base64
import hashlib
import io
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "BL-CLIENT-ANDROID/assets"
SOURCE = ASSETS / "user_launcher_icon.webp.b64"
TARGETS = (
    ASSETS / "bounty_launcher_icon_arm64.webp.b64",
    ASSETS / "user_launcher_icon.webp.b64",
)
EXPECTED_SHA256 = "63e634b8ffa2f0c8de401d75fc5428bb1293d66ff092b1a21cc583117e721258"

if not SOURCE.is_file() or SOURCE.stat().st_size == 0:
    raise SystemExit(f"The user's uploaded app icon is missing: {SOURCE}")

encoded = SOURCE.read_text(encoding="ascii").strip()
try:
    raw = base64.b64decode(encoded, validate=True)
    with Image.open(io.BytesIO(raw)) as opened:
        opened.load()
        if opened.format != "WEBP" or opened.width != opened.height or opened.width < 96:
            raise ValueError(f"Expected a square WebP >=96px, got {opened.format} {opened.size}")
        size = opened.size
        image = opened.convert("RGB")
    digest = hashlib.sha256(raw).hexdigest()
    if digest != EXPECTED_SHA256:
        raise ValueError(f"Unexpected icon content SHA-256: {digest}")
    if image.getbbox() is None or max(hi - lo for lo, hi in image.getextrema()) < 2:
        raise ValueError("The uploaded icon is blank.")
except Exception as exc:
    raise SystemExit(f"Cannot validate the user's uploaded BOUNTY CLIENT icon: {exc}") from exc

# Preserve the user's uploaded image bytes exactly; Android density assets are generated later.
for target in TARGETS:
    target.write_text(encoded + "\\n", encoding="ascii")
    stored = base64.b64decode(target.read_text(encoding="ascii").strip(), validate=True)
    if stored != raw:
        raise SystemExit(f"Icon source mismatch after writing: {target}")

print(f"Verified the exact locally committed user icon: {size[0]}x{size[1]} WebP, SHA-256 {digest}.")
