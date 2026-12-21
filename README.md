# BL-Client 0.0.0

BL-Client is an Android launcher for Minecraft: Java Edition. This branch replaces the Android Bedrock companion direction with a Java Edition codebase based on the open-source PojavLauncher project.

## Upstream source

The upstream PojavLauncher repository is archived. This project pins the final upstream source commit so builds remain reproducible:

- Upstream: https://github.com/PojavLauncherTeam/PojavLauncher
- Pinned commit: `b12ad048157b3aa255d078c235dd4571e1900309`
- License: GNU GPL-3.0. Preserve copyright and license notices and provide corresponding source for distributed modified builds.

Run `scripts/get_pojav_source.sh` to place the pinned upstream source in `third_party/PojavLauncher`.

## BL-Client product requirements

- Product name and visible branding: BL-Client; initial version: 0.0.0.
- Android, Minecraft Java Edition only; landscape-first layout.
- Monochrome black/white UI, rounded surfaces, readable modern typography.
- Keep the in-game touch-control system. Add a left-edge slide-out overlay: swipe from the left edge toward the center to open it, and swipe it back left or tap the close handle to hide it without leaving the game. It must not block normal gameplay when closed.
- In the overlay, provide clear actions for editing controls: move, resize, stretch, change opacity, add/remove buttons, and save layouts/presets.
- First-launch welcome/onboarding screen explaining the launcher, account setup, version installation, controls and performance settings. In addition, the first time the player enters a Minecraft world, show a short in-game tip explaining how to open/close the left-edge overlay and edit controls. Each hint is shown once, can be dismissed, and can be reopened from Help.
- Minecraft version catalog and install/download progress with cancellation. Support Java runtimes and mod loaders only where compatible with the selected Minecraft version.
- Performance settings should expose safe, device-aware RAM, FPS, resolution and renderer options. Never promise that every Minecraft version/mod works on every Android device.

## Build status

This branch is the Java Edition migration baseline. The pinned upstream source must be fetched before Android builds can run. BL-specific UI replacement, overlay refinements, first-run onboarding and build verification are tracked as implementation work; this README does not claim those features are already complete.

## Android target

Initial testing target: ARM64 Android phones, landscape orientation. Keep memory defaults conservative for devices with 6 GB RAM.

## Disclaimer

BL-Client is an unofficial third-party project and is not affiliated with, endorsed by, or associated with Mojang Studios or Microsoft. Minecraft is a trademark of Microsoft.
