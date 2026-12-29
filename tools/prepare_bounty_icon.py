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

if not SOURCE.is_file() or SOURCE.stat().st_size == 0:
    raise SystemExit(f"The user's uploaded app icon is missing: {SOURCE}")

try:
    raw = base64.b64decode(SOURCE.read_text(encoding="ascii").strip(), validate=True)
    with Image.open(io.BytesIO(raw)) as opened:
        opened.load()
        if opened.format != "WEBP" or opened.width != opened.height or opened.width < 96:
            raise ValueError(f"Expected a square WebP >=96px, got {opened.format} {opened.size}")
        image = opened.convert("RGB")
except Exception as exc:
    raise SystemExit(f"Cannot decode the user's uploaded BOUNTY CLIENT icon: {exc}") from exc

buffer = io.BytesIO()
image.save(buffer, "WEBP", quality=92, method=6)
encoded_bytes = buffer.getvalue()
encoded = base64.b64encode(encoded_bytes).decode("ascii")
digest = hashlib.sha256(encoded_bytes).hexdigest()

for target in TARGETS:
    target.write_text(encoded + "\n", encoding="ascii")
    stored = base64.b64decode(target.read_text(encoding="ascii").strip(), validate=True)
    if stored != encoded_bytes:
        raise SystemExit(f"Icon source mismatch after writing: {target}")
    with Image.open(io.BytesIO(stored)) as check:
        check.load()
        if check.format != "WEBP" or check.size != image.size:
            raise SystemExit(f"Invalid generated user icon: {target} {check.format} {check.size}")

print(f"Loaded the user's locally committed icon: {image.width}x{image.height} WebP, SHA-256 {digest}.")
