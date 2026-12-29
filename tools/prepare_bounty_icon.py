#!/usr/bin/env python3
"""Fetch and prepare the exact user-provided BOUNTY CLIENT app icon for ARM64."""
from pathlib import Path
import base64
import hashlib
import io
import urllib.request
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "BL-CLIENT-ANDROID/assets"
ICON_URL = "https://i.postimg.cc/RVs715m8/7927bb38b622a02322eb463760317042.jpg"
ASSETS.mkdir(parents=True, exist_ok=True)

request = urllib.request.Request(
    ICON_URL,
    headers={"User-Agent": "BOUNTY-CLIENT-Android-Build/1.2.0"}
)
try:
    with urllib.request.urlopen(request, timeout=45) as response:
        original = response.read(12 * 1024 * 1024 + 1)
except Exception as exc:
    raise SystemExit(f"Cannot fetch the user's current BOUNTY CLIENT icon from the supplied image URL: {exc}") from exc
if len(original) > 12 * 1024 * 1024 or len(original) < 4096:
    raise SystemExit(f"Unexpected user icon download size: {len(original)} bytes")

try:
    with Image.open(io.BytesIO(original)) as opened:
        opened.load()
        if opened.width != opened.height or opened.width < 512:
            raise ValueError(f"Expected the user's square high-resolution icon, got {opened.size}")
        icon = opened.convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)
except Exception as exc:
    raise SystemExit(f"The supplied BOUNTY CLIENT icon is not a valid square image: {exc}") from exc

encoded_buffer = io.BytesIO()
icon.save(encoded_buffer, "WEBP", quality=92, method=6)
icon_bytes = encoded_buffer.getvalue()
encoded = base64.b64encode(icon_bytes).decode("ascii")
digest = hashlib.sha256(icon_bytes).hexdigest()

# Both build-time consumers must receive the same user-supplied image.
for name in ("bounty_launcher_icon_arm64.webp.b64", "user_launcher_icon.webp.b64"):
    (ASSETS / name).write_text(encoded + "\n", encoding="ascii")

# Re-read and validate the on-disk files before the icon-generation step runs.
for name in ("bounty_launcher_icon_arm64.webp.b64", "user_launcher_icon.webp.b64"):
    stored = (ASSETS / name).read_text(encoding="ascii").strip()
    if stored != encoded:
        raise SystemExit(f"Icon source mismatch after writing: {name}")
    decoded = base64.b64decode(stored, validate=True)
    with Image.open(io.BytesIO(decoded)) as check:
        check.load()
        if check.format != "WEBP" or check.size != (512, 512):
            raise SystemExit(f"Invalid generated user icon resource: {name} {check.format} {check.size}")

print(
    f"Prepared the exact user-provided BOUNTY CLIENT icon: "
    f"{len(original)} source bytes -> {len(icon_bytes)} WebP bytes, "
    f"512x512, SHA-256 {digest}."
)
