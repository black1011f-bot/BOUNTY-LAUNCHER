#!/usr/bin/env python3
"""Verify the exact user-supplied BOUNTY CLIENT icon source."""
from pathlib import Path
import base64, hashlib, io
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
source = ROOT / "BL-CLIENT-ANDROID/assets/bounty_launcher_icon_arm64.webp.b64"
encoded = source.read_text(encoding="ascii").strip()
raw = base64.b64decode(encoded, validate=True)
digest = hashlib.sha256(raw).hexdigest()
expected = "8bb6449034fdd7405708eb84b4fe2dc49595089dcd93b46e1574a7903dd5316a"
if len(encoded) != 10840 or digest != expected:
    raise SystemExit(f"User icon integrity check failed: bytes={len(raw)}, b64={len(encoded)}, sha256={digest}")
with Image.open(io.BytesIO(raw)) as im:
    im.load()
    if im.format != "WEBP" or im.size != (256, 256):
        raise SystemExit(f"Expected user icon WEBP 256x256, got {im.format} {im.size}")
print(f"Verified the user-supplied BOUNTY CLIENT icon: {len(raw)} bytes, SHA-256 {digest}.")
