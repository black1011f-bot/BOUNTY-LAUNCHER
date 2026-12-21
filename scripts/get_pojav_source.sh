#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="$ROOT/third_party/PojavLauncher"
COMMIT="b12ad048157b3aa255d078c235dd4571e1900309"
REPO="https://github.com/PojavLauncherTeam/PojavLauncher.git"

if ! command -v git >/dev/null 2>&1; then
  echo "Git is required to fetch the BL-Client Java Edition base." >&2
  exit 1
fi

if [ -d "$DEST/.git" ]; then
  git -C "$DEST" fetch --depth 1 origin "$COMMIT"
  git -C "$DEST" checkout --detach "$COMMIT"
else
  mkdir -p "$(dirname "$DEST")"
  git clone --filter=blob:none --no-checkout "$REPO" "$DEST"
  git -C "$DEST" fetch --depth 1 origin "$COMMIT"
  git -C "$DEST" checkout --detach "$COMMIT"
fi

echo "PojavLauncher source pinned at $COMMIT in $DEST"
