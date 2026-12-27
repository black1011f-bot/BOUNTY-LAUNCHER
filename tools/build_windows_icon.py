#!/usr/bin/env python3
"""Build Windows ICO/PNG resources from the original Android 1.0.53 app icon."""
from __future__ import annotations

import base64
import io
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "BL-CLIENT-ANDROID" / "assets" / "bounty_client_app_icon.webp.b64"
RESOURCES = ROOT / "BountyLauncher" / "Resources"
ICO = RESOURCES / "BOUNTY-CLIENT.ico"
PNG = RESOURCES / "BOUNTY-CLIENT.png"

if not SOURCE.is_file():
    raise SystemExit(f"Original BL-Client icon asset is missing: {SOURCE}")

encoded = "".join(SOURCE.read_text(encoding="ascii").split())
encoded += "=" * (-len(encoded) % 4)
try:
    raw = base64.b64decode(encoded, validate=True)
except Exception as exc:
    raise SystemExit(f"Could not decode original app icon: {exc}") from exc

if len(raw) < 4000 or not raw.startswith(b"RIFF") or raw[8:12] != b"WEBP":
    raise SystemExit("The Android 1.0.53 icon is not a valid WebP asset.")

RESOURCES.mkdir(parents=True, exist_ok=True)
try:
    with Image.open(io.BytesIO(raw)) as source:
        image = source.convert("RGBA")
        width, height = image.size
        if width != height:
            side = min(width, height)
            left = (width - side) // 2
            top = (height - side) // 2
            image = image.crop((left, top, left + side, top + side))
        image = image.resize((512, 512), Image.Resampling.LANCZOS)
        image.save(PNG, format="PNG", optimize=True)
        image.save(
            ICO,
            format="ICO",
            sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
        )
except Exception as exc:
    raise SystemExit(f"Could not convert original app icon to Windows resources: {exc}") from exc

if not ICO.is_file() or ICO.stat().st_size < 1000:
    raise SystemExit("Windows ICO generation returned an invalid file.")
print(f"Generated {ICO.relative_to(ROOT)} ({ICO.stat().st_size} bytes)")
print(f"Generated {PNG.relative_to(ROOT)} ({PNG.stat().st_size} bytes)")
