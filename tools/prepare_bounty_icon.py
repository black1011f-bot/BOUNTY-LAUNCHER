#!/usr/bin/env python3
"""Reassemble and verify the user's exact BOUNTY CLIENT ARM64 icon source."""
from pathlib import Path
import base64
import hashlib

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "BL-CLIENT-ANDROID/assets"
CHUNKS = ASSETS / "icon_chunks"
ORDER = [
    "part01.b64", "part02.b64", "part03.b64", "part04.b64",
    "part05a.b64", "part05b.b64", "part05c.b64", "part05d.b64",
    "part05e.b64", "part05f.b64", "part05g.b64",
    "part06.b64", "part07.b64", "part08.b64",
]
expected_lengths = [2332, 2332, 2332, 2332, 583, 146, 146, 146, 145, 583, 583, 2332, 2332, 2332]
parts = []
for name, expected_length in zip(ORDER, expected_lengths):
    path = CHUNKS / name
    if not path.is_file():
        raise SystemExit(f"Missing original user icon data: {path}")
    value = path.read_text(encoding="ascii").strip()
    if len(value) != expected_length:
        raise SystemExit(f"Corrupt icon fragment {name}: {len(value)} != {expected_length}")
    parts.append(value)
encoded = "".join(parts)
if len(encoded) != 18660:
    raise SystemExit(f"Unexpected icon Base64 length: {len(encoded)}")
image = base64.b64decode(encoded, validate=True)
digest = hashlib.sha256(image).hexdigest()
expected = "b33e0d74a2a5e78afe5c2fc596724489ef3f12d49c68ac6d1d74efe1b5754b9f"
if digest != expected:
    raise SystemExit(f"User icon integrity check failed: {digest}")
(ASSETS / "bounty_launcher_icon_arm64.webp.b64").write_text(encoded, encoding="ascii")
print(f"Verified the exact user-supplied app icon: {len(image)} bytes, SHA-256 {digest}.")
