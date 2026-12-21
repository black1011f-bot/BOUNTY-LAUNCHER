# BL Client — Xelo codebase integration

This repository tracks the upstream Xelo Client source as a Git submodule at `third_party/Xelo-Client`.

- Upstream: https://github.com/Xelo-Client/Xelo-Client
- Upstream branch: `master`
- Upstream license: GNU GPL v3.0 (see `third_party/Xelo-Client/LICENSE` after cloning with submodules)
- BL Client application identity and branding are maintained separately in this repository.

## Get the complete source

Clone with submodules:

```bash
git clone --recurse-submodules https://github.com/black1011f-bot/BOUNTY-LAUNCHER.git
cd BOUNTY-LAUNCHER
git submodule update --init --recursive
```

If you already cloned the repository:

```bash
git submodule update --init --recursive
```

## BL rebrand direction

The BL Client UI is intended to use a black / white / graphite palette, rounded cards, readable typography, and BL branding. Remove upstream promotional links and third-party branding from ordinary app screens while retaining required copyright and GPL notices. Keep upstream attribution and license texts in the distributed source.

## Android build notes

The upstream Android project is in `third_party/Xelo-Client`. Its current build configuration targets Android SDK 36, Java/Kotlin 21, and ARM64 native libraries; it requires a compatible Android SDK/NDK and its Git submodules. The separate `BOUNTY-LAUNCHER-MOBILE` Compose companion is not the Xelo-based launcher and must not be presented as a completed Xelo port.
