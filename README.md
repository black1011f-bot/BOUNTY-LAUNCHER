# BOUNTY LAUNCHER

**BOUNTY LAUNCHER** is an independently branded Windows build based on the open-source Prism Launcher project. It is not an official Prism Launcher or Minecraft release.

## What is changed

- BOUNTY name, application ID, executable name and monochrome voxel logo.
- Dark black/white Qt theme with readable text, rounded controls, and clear hover/selected states.
- Larger 16:9 main window.
- Larger skin-management preview area. Prism's existing OpenGL renderer displays the actual Minecraft skin on a 3D model (Classic/Steve and Slim/Alex), rather than a flat set of colour blocks.
- The task progress dialog uses the label **Cancel**. Its existing task-abort action is retained, so cancellable downloads and installs can be stopped.
- Prism's Minecraft instance manager, version installation, mod-loader/modpack support, Microsoft account flow and other upstream functionality are retained.

## Windows build

The `prism-rework` branch contains a GitHub Actions workflow. It checks out the pinned Prism Launcher source, applies the BOUNTY patch, creates the icon and builds/packages the Windows x64 application.

The Windows package is built using the upstream Prism CMake/Qt/vcpkg toolchain. It is not a .NET launcher and is not a one-file self-contained EXE: the setup installer installs the application and its required Qt/native runtime files. A portable ZIP is also produced.

## Microsoft and CurseForge configuration

This is a derivative build, so it must not reuse Prism Launcher's platform API credentials.

- To enable Microsoft authentication in the BOUNTY build, configure the GitHub Actions repository secret `BOUNTY_MSA_CLIENT_ID` with a Microsoft identity application Client ID that is configured for the Minecraft/Xbox sign-in flow and the appropriate redirect settings.
- To enable CurseForge integration, configure `BOUNTY_CURSEFORGE_API_KEY` with an API key issued for this derivative application and in accordance with CurseForge's current third-party API terms.

If these secrets are not configured, those integrations may be unavailable. Modrinth functionality is not dependent on the CurseForge API key.

## License and source

Prism Launcher is licensed under **GNU GPL v3.0**. This BOUNTY derivative remains under GPL-3.0. The upstream copyright notices and credits must be preserved. Modified files carry BOUNTY change markers where applicable.

The GitHub Actions release includes the corresponding modified source archive. The source branch and the pinned upstream source are also available here:

- BOUNTY customization: [this repository](https://github.com/black1011f-bot/BOUNTY-LAUNCHER/tree/prism-rework)
- Upstream source: [PrismLauncher/PrismLauncher](https://github.com/PrismLauncher/PrismLauncher)
- Pinned upstream revision: [4ecd732a012a914871bb7ef59c49fdb2f705ddb4](https://github.com/PrismLauncher/PrismLauncher/commit/4ecd732a012a914871bb7ef59c49fdb2f705ddb4)

Read the included [LICENSE](LICENSE) before redistributing binaries. Source recipients must receive the corresponding source under GPL-3.0.

## Disclaimer

BOUNTY LAUNCHER is an unofficial third-party project. It is not affiliated with, endorsed by, or associated with Mojang Studios, Microsoft, or the Prism Launcher project. Minecraft is a trademark of Microsoft.


## BOUNTY MENU (Fabric)

A separate client-side Fabric mod is included in `bounty-menu/` for Minecraft Java 1.21.11. It opens in-game with Left Ctrl by default; the key can be rebound in Minecraft Options → Controls → Key Binds → BOUNTY MENU. The first release contains single-player-only coordinate and FPS HUD toggles.

The mod is built by the **Build BOUNTY MENU (Fabric)** GitHub Actions workflow. Use a matching Fabric 1.21.11 instance with Fabric Loader and Fabric API. See [bounty-menu/README.md](bounty-menu/README.md) for installation details.
