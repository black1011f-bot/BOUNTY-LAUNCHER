#!/usr/bin/env python3
"""Prepare the exact user-uploaded 1.2.02 launcher icon from the committed media asset."""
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
EXPECTED_SHA256 = "3b641f1e3a13a09ca4df301771a906a3aa2c400f6d4c85526b7cfa45cd4963fc"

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
    raise SystemExit(f"Cannot validate the user's uploaded BOUNTY Launcher icon: {exc}") from exc

for target in TARGETS:
    target.write_text(encoded + "\n", encoding="ascii")
    stored = base64.b64decode(target.read_text(encoding="ascii").strip(), validate=True)
    if stored != raw:
        raise SystemExit(f"Icon source mismatch after writing: {target}")

print(f"Verified the exact 1.2.02 user icon: {size[0]}x{size[1]} WebP, SHA-256 {digest}.")
