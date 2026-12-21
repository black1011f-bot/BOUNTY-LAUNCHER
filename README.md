# BL-Client 0.0.0

BL-Client is the Android launcher edition of Bounty Gaming for **Minecraft: Java Edition**. The Windows launcher remains a separate desktop target.

## Android source base

The Android Java Edition source is connected as the pinned Git submodule `third_party/FoldCraftLauncher`:

- Project: https://github.com/FCL-Team/FoldCraftLauncher
- Pinned upstream commit: `d2e6fea90f3928bbaacdfca04b16b222c0118ee3`
- License: GNU GPL-3.0
- Launcher core: HMCL-derived FCL core.
- Android game runtime: Amethyst-Android. This is a separate runtime backend used by FCL; it is not the PojavLauncher app or its launcher UI. Its upstream lineage and all third-party notices must remain documented in source distributions.

The submodule is pinned to a specific upstream commit so builds do not silently change when upstream updates.

## BL-Client requirements

- Product name: **BL-Client**. Initial app version: **0.0.0**.
- Android, Minecraft Java Edition only. Bedrock/mobile companion code is removed from this branch.
- Landscape-first interface, black/white visual system, rounded surfaces and readable modern typography.
- First-run onboarding covering accounts, installing versions, controls and performance settings. It must be dismissible and available again from Help.
- Minecraft version catalog and installation progress, including cancellation. Java runtimes and mod loaders are offered only where compatible with the selected game version.
- In-game controls drawer opened with a swipe from the left edge and closed by swiping it back or using its close handle. When closed, it must not obstruct gameplay.
- A short one-time tip on the first world entry explains the left-edge drawer and control editing. It can be reopened from Help.
- Control editor should explain each action and allow users to move, resize, stretch, adjust opacity, add/remove buttons and save layouts/presets.
- Performance settings for RAM, FPS, resolution and renderer. Defaults must be conservative on 6 GB devices; compatibility and performance depend on the phone and Minecraft version.

## Build locally

Requirements: Git with submodule support, Python 3, JDK 17, Android SDK 36, Android NDK 27.0.12077973 and CMake 3.22.1.

```bash
git clone --recurse-submodules https://github.com/black1011f-bot/BOUNTY-LAUNCHER.git
cd BOUNTY-LAUNCHER
git checkout bl-client-android-foldcraft
git submodule update --init --recursive
python3 tools/brand_fcl.py third_party/FoldCraftLauncher
cd third_party/FoldCraftLauncher
./gradlew assemblefordebug -Darch=arm64 --no-daemon
```

The CI workflow builds an ARM64 debug APK for testing. A release APK is not published until signing, runtime compatibility and the BL-Client UI are verified.

## Current implementation status

- [x] Separate Android Java Edition branch.
- [x] FCL source pinned as a Git submodule.
- [x] Bedrock companion app and its Android build workflow removed from this branch.
- [x] Build-time branding patch sets BL-Client, version 0.0.0 and the black/white base palette.
- [x] Left-edge drawer is unlocked in the gameplay overlay.
- [ ] Custom BL-Client onboarding and first-world tip.
- [ ] Finish the control editor changes and layout presets.
- [ ] Verify ARM64 build and test on real Android devices.
- [ ] Produce a signed release APK.

This list describes work in this branch; it does not claim that an APK has already been built or tested.

## Legal

BL-Client is an unofficial third-party project and is not affiliated with Mojang Studios or Microsoft. Minecraft is a trademark of Microsoft. Preserve all upstream copyright notices, licenses and third-party acknowledgements. See [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md).
