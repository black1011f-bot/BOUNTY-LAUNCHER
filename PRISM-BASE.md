# Prism Launcher base used by BOUNTY LAUNCHER

- Upstream repository: https://github.com/PrismLauncher/PrismLauncher
- Branch at source review: `develop`
- Pinned commit used by the build workflow: `4ecd732a012a914871bb7ef59c49fdb2f705ddb4`
- Upstream license: GNU GPL v3.0
- BOUNTY patch date: 2026-12-21

This repository is a modified derivative build, not a fork presented as official Prism Launcher. Original copyright notices and GPL-3.0 terms are retained. The build downloads the pinned upstream source and applies the scripts in `branding/`. The GitHub Actions workflow also creates an archive of the patched source tree for each release.

The upstream project contains the Minecraft version/instance management and launch implementation, the account flow, cancellable tasks and the OpenGL skin renderer. BOUNTY changes branding, styles and selected layout proportions.
