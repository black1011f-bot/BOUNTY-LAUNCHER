# BL-Client 0.0.1

BL-Client is the Android launcher edition of Bounty Gaming for **Minecraft: Java Edition**. The Windows launcher remains a separate desktop target.

## What's new in 0.0.1

- Android package version is now `0.0.1` (version code 2), so it can update a prior 0.0.0 install when the package signature matches.
- Added the exact Bounty Launcher icon supplied by the user to the Android launcher icon resources.\n- Added a one-time in-game hint for opening and closing the left-edge controls drawer.
- Improved first-run walkthrough text in Russian, including clearer controller-editing instructions.
- Added a direct standalone APK release asset so users do not have to extract an APK from the Actions ZIP artifact.
- Fixed the Android SDK setup in the CI workflow.

## Download

The direct ARM64 APK is published as the GitHub Release asset:

https://github.com/black1011f-bot/BOUNTY-LAUNCHER/releases/tag/v0.0.1

Choose the `.apk` file, not the Actions ZIP archive. The Actions ZIP is retained for build diagnostics and contains the same APK.

## Android source base

The Android Java Edition source is connected as the pinned Git submodule `third_party/FoldCraftLauncher`:

- Project: https://github.com/FCL-Team/FoldCraftLauncher
- Pinned upstream commit: `d2e6fea90f3928bbaacdfca04b16b222c0118ee3`
- License: GNU GPL-3.0
- Launcher core: HMCL-derived FCL core.
- Android game runtime: Amethyst-Android. This is a separate runtime backend used by FCL; it is not the PojavLauncher app or its launcher UI. Its upstream lineage and all third-party notices must remain documented in source distributions.

The submodule is pinned to a specific upstream commit so builds do not silently change when upstream updates.

## BL-Client requirements

- Product name: **BL-Client**. Current app version: **0.0.1**.
- Android, Minecraft Java Edition only. Bedrock/mobile companion code is removed from this branch.
- Landscape-first interface, black/white visual system, rounded surfaces and readable modern typography.
- The existing first-run launcher walkthrough explains the account, version, play, management, download and controls areas.
- Minecraft version catalog and installation progress, including cancellation. Java runtimes and mod loaders are offered only where compatible with the selected game version.
- In-game controls drawer opened with a swipe from the left edge and closed by swiping it back. When closed, it does not obstruct gameplay.
- A one-time hint on the first game launch explains the left-edge drawer. Controller-editing instructions are included in the first-run walkthrough.
- The control editor retains the upstream layout system; users can configure on-screen buttons and save control layouts.
- Performance settings for RAM, FPS, resolution and renderer. Compatibility and performance depend on the phone and Minecraft version.

## Build locally

Requirements: Git with submodule support, Python 3, JDK 17, Android SDK 35, Android NDK 27.0.12077973 and CMake 3.22.1.

```bash
git clone --recurse-submodules https://github.com/black1011f-bot/BOUNTY-LAUNCHER.git
cd BOUNTY-LAUNCHER
git checkout bl-client-android-foldcraft
git submodule update --init --recursive
python3 tools/brand_fcl.py third_party/FoldCraftLauncher
cd third_party/FoldCraftLauncher
./gradlew assemblefordebug -Darch=arm64 --no-daemon
```

The CI workflow builds an ARM64 debug APK, retains a ZIP artifact for diagnostics, and publishes the standalone APK as a GitHub Release asset.

## Current implementation status

- [x] Separate Android Java Edition branch.
- [x] FCL source pinned as a Git submodule.
- [x] Bedrock companion app and its Android build workflow removed from this branch.
- [x] BL-Client branding and version 0.0.1.\n- [x] User-supplied Bounty Launcher icon applied to Android launcher resources.
- [x] Black/white base palette.
- [x] Left-edge in-game drawer enabled.
- [x] One-time in-game hint for opening the drawer.
- [x] First-run Russian walkthrough copy.
- [x] CI creates a direct APK release asset.
- [ ] Verify installation and gameplay on a physical Android device.
- [ ] Finish additional BL-specific UI customization and control presets.

This list distinguishes automated build success from real-device testing. No claim is made that every game version or mod works on every Android device.

## Legal

BL-Client is an unofficial third-party project and is not affiliated with Mojang Studios or Microsoft. Minecraft is a trademark of Microsoft. Preserve all upstream copyright notices, licenses and third-party acknowledgements. See [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md).
