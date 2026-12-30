#!/usr/bin/env python3
"""Assemble and verify the exact user-provided 1.2.02 wallpaper and app icon assets."""
from pathlib import Path
import base64
import hashlib
import io
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "BL-CLIENT-ANDROID/assets"
PARTS = ASSETS / "media_parts"

EXPECTED = {
    "background": {
        "count": 7,
        "sha256": "6a42978183f381428e506a464c1c8b0422082e8fda77b771923d3930ac9187dc",
        "format": "WEBP",
        "size": (640, 333),
    },
    "icon": {
        "count": 6,
        "sha256": "3b641f1e3a13a09ca4df301771a906a3aa2c400f6d4c85526b7cfa45cd4963fc",
        "format": "WEBP",
        "size": (384, 384),
    },
}

def assemble(prefix: str, count: int) -> tuple[str, bytes]:
    chunks = []
    for index in range(count):
        path = PARTS / f"{prefix}_{index:02d}.b64"
        if not path.is_file() or path.stat().st_size == 0:
            raise SystemExit(f"Missing image asset chunk: {path}")
        value = path.read_text(encoding="ascii").strip()
        if not value or any(ch.isspace() for ch in value):
            raise SystemExit(f"Invalid base64 chunk formatting: {path}")
        chunks.append(value)
    encoded = "".join(chunks)
    try:
        raw = base64.b64decode(encoded, validate=True)
    except Exception as exc:
        raise SystemExit(f"Cannot decode {prefix} image chunks: {exc}") from exc
    return encoded, raw

def verify_image(label: str, raw: bytes) -> None:
    expected = EXPECTED[label]
    digest = hashlib.sha256(raw).hexdigest()
    if digest != expected["sha256"]:
        raise SystemExit(f"{label} SHA-256 mismatch: expected {expected['sha256']}, got {digest}")
    try:
        with Image.open(io.BytesIO(raw)) as image:
            image.load()
            if image.format != expected["format"] or image.size != expected["size"]:
                raise ValueError(f"expected {expected['format']} {expected['size']}, got {image.format} {image.size}")
            if image.convert("RGB").getbbox() is None:
                raise ValueError("image is blank")
    except Exception as exc:
        raise SystemExit(f"Invalid {label} image: {exc}") from exc

bg_encoded, bg_raw = assemble("background", EXPECTED["background"]["count"])
icon_encoded, icon_raw = assemble("icon", EXPECTED["icon"]["count"])
verify_image("background", bg_raw)
verify_image("icon", icon_raw)

# The first uploaded photo is the only wallpaper source for Home and every inner screen.
# The second uploaded photo is reserved exclusively for the application shortcut icon.
for name in ("user_background_primary.webp.b64", "user_background_secondary.webp.b64"):
    target = ASSETS / name
    target.write_text(bg_encoded + "\n", encoding="ascii")
    if base64.b64decode(target.read_text(encoding="ascii").strip(), validate=True) != bg_raw:
        raise SystemExit(f"Wallpaper asset write verification failed: {target}")

icon_target = ASSETS / "user_launcher_icon.webp.b64"
icon_target.write_text(icon_encoded + "\n", encoding="ascii")
if base64.b64decode(icon_target.read_text(encoding="ascii").strip(), validate=True) != icon_raw:
    raise SystemExit("Application icon asset write verification failed.")

print(
    "Verified 1.2.02 user media: wallpaper 640x333 WebP "
    f"({len(bg_raw)} bytes, SHA-256 {EXPECTED['background']['sha256']}); "
    "app icon 384x384 WebP "
    f"({len(icon_raw)} bytes, SHA-256 {EXPECTED['icon']['sha256']})."
)
print("The first uploaded image is used by both wallpaper slots; the second is only the app icon.")
