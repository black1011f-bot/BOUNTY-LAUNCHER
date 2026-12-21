# BL Client

BL Client is being developed from the open-source Xelo Client Bedrock launcher codebase, with a separate BL identity and a monochrome interface.

## Source and license

The Xelo source is pinned as a Git submodule at `third_party/Xelo-Client`.
- Upstream: https://github.com/Xelo-Client/Xelo-Client
- License: GNU GPL v3.0. Keep the upstream license and copyright notices, and provide corresponding source when distributing modified builds.

## Get the complete source

```bash
git clone --recurse-submodules -b bl-client-xelo-port https://github.com/black1011f-bot/BOUNTY-LAUNCHER.git
cd BOUNTY-LAUNCHER
git submodule update --init --recursive
```

## Android download and installation

Successful builds are published as a **direct APK file** in [GitHub Releases](https://github.com/black1011f-bot/BOUNTY-LAUNCHER/releases). Download `BL-Client-v1.0-android.apk` itself; it is not a ZIP and does not need to be extracted. The build targets ARM64 Android devices (Android 8.0 or newer). On first install, Android may ask you to allow installation from the browser or file manager used to download the APK.

The launcher UI is landscape-oriented, uses the supplied BL artwork, and includes the in-game mod menu/overlay. The menu displays a reminder to use gameplay modifications only in a single-player world. It is not a technical multiplayer-state lock.

## Branding and build

The reproducible BL branding patch is `scripts/apply_bl_branding.py`. It changes the package ID to `com.bountygaming.blclient`, sets the visible app name/version, applies grayscale accents, removes upstream promotional prompts, and hides upstream social/donation buttons from the ordinary UI.

Build workflow: **Actions → Build BL Client (Xelo base)**. The workflow initializes nested native submodules, applies the BL patch, and runs the upstream Android build with Java 21 / SDK 36 / NDK 27.2.12479018.

The existing `BOUNTY-LAUNCHER-MOBILE` Compose companion is separate and is not the Xelo-based BL Client APK.
