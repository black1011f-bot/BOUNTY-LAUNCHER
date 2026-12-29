#!/usr/bin/env python3
"""Verify the exact user-supplied BOUNTY CLIENT icon used for ARM64 builds."""
from pathlib import Path
import base64
import hashlib
import io
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "BL-CLIENT-ANDROID/assets"
source = ASSETS / "bounty_launcher_icon_arm64.webp.b64"
mirror = ASSETS / "user_launcher_icon.webp.b64"
encoded = source.read_text(encoding="ascii").strip()
raw = base64.b64decode(encoded, validate=True)
digest = hashlib.sha256(raw).hexdigest()
expected = "0c671d6f88be00638b35278ef21ad1b37e6e3d875f91eb51315784a3c367ea81"
if len(encoded) != 13540 or digest != expected:
    raise SystemExit(f"User icon integrity check failed: bytes={len(raw)}, b64={len(encoded)}, sha256={digest}")
with Image.open(io.BytesIO(raw)) as im:
    im.load()
    if im.format != "WEBP" or im.size != (224, 224):
        raise SystemExit(f"Expected new user icon WEBP 224x224, got {im.format} {im.size}")
if not mirror.is_file() or mirror.read_text(encoding="ascii").strip() != encoded:
    raise SystemExit("The patch-chain icon source does not match the verified ARM64 user icon.")
print(f"Verified the user's December 29 BOUNTY CLIENT icon: {len(raw)} bytes, SHA-256 {digest}.")
