#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
git submodule update --init --recursive third_party/FoldCraftLauncher
python3 tools/brand_fcl.py third_party/FoldCraftLauncher
echo "Android source is ready. Build from third_party/FoldCraftLauncher with: ./gradlew assemblefordebug -Darch=arm64"
